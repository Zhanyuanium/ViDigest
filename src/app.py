import os
import uuid
import logging
from flask import Flask, request, jsonify, send_from_directory
from config import config
from video_processor import video_processor
from qa_system import qa_system

# 配置日志
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# 创建Flask应用，设置静态文件目录
app = Flask(__name__, static_folder='../frontend', static_url_path='')

# 存储任务状态
tasks = {}


@app.route('/')
def index():
    """首页"""
    return send_from_directory(app.static_folder, 'index.html')


@app.route('/upload', methods=['POST'])
def upload_video():
    """上传视频文件"""
    if 'video' not in request.files:
        return jsonify({"error": "No video file provided"}), 400
    
    video_file = request.files['video']
    if video_file.filename == '':
        return jsonify({"error": "No video file selected"}), 400
    
    # 生成任务ID
    task_id = str(uuid.uuid4())
    
    # 保存文件
    temp_dir = config.get("storage", "temp_dir")
    video_path = os.path.join(temp_dir, f"{task_id}_{video_file.filename}")
    video_file.save(video_path)
    
    # 初始化任务状态
    tasks[task_id] = {
        "status": "processing",
        "progress": 0
    }
    
    # 异步处理视频（简化为同步处理）
    try:
        result = video_processor.process_video(video_path, task_id)
        tasks[task_id].update(result)
        tasks[task_id]["status"] = "completed"
        tasks[task_id]["progress"] = 100
        
        # 添加视频数据到问答系统
        qa_system.add_video_data(
            task_id, 
            result.get("transcript", ""), 
            result.get("summary", "")
        )
        
        return jsonify({
            "task_id": task_id,
            "status_url": f"/status/{task_id}",
            "summary_url": f"/summary/{task_id}"
        })
    except Exception as e:
        logger.error(f"Error processing video: {e}")
        tasks[task_id]["status"] = "failed"
        tasks[task_id]["error"] = str(e)
        return jsonify({"error": "Failed to process video"}), 500


@app.route('/status/<task_id>')
def get_status(task_id):
    """获取任务状态"""
    if task_id not in tasks:
        return jsonify({"error": "Task not found"}), 404
    
    task = tasks[task_id]
    return jsonify({
        "task_id": task_id,
        "status": task["status"],
        "progress": task.get("progress", 0)
    })


@app.route('/summary/<task_id>')
def get_summary(task_id):
    """获取视频摘要"""
    if task_id not in tasks:
        return jsonify({"error": "Task not found"}), 404
    
    task = tasks[task_id]
    if task["status"] != "completed":
        return jsonify({"error": "Task not completed yet"}), 400
    
    return jsonify({
        "task_id": task_id,
        # "segments": task.get("segments", []),
        "transcript": task.get("transcript", ""),
        "summary": task.get("summary", "")
    })


@app.route('/ask', methods=['POST'])
def ask_question():
    """问答接口"""
    data = request.get_json()
    
    if not data:
        return jsonify({"error": "No data provided"}), 400
    
    task_id = data.get("task_id")
    question = data.get("question")
    
    if not task_id or not question:
        return jsonify({"error": "task_id and question are required"}), 400
    
    # 回答问题
    result = qa_system.answer_question(task_id, question)
    
    if "error" in result:
        return jsonify(result), 404
    
    return jsonify(result)


@app.route('/config')
def get_config():
    """获取当前配置"""
    runtime_config = config.get_runtime_config()
    return jsonify({
        "torch_device": runtime_config.get("torch_device", "cpu"),
        "summary_model_source": runtime_config.get("summary_model_source", "restful")
    })


if __name__ == '__main__':
    app.run(debug=True, host='0.0.0.0', port=5000)