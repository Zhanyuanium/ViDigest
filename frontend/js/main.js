// 全局变量
let taskId = null;
let taskStatus = 'idle'; // idle, processing, completed, failed

// DOM元素
const uploadArea = document.getElementById('upload-area');
const fileInput = document.getElementById('file-input');
const uploadBtn = document.getElementById('upload-btn');
const submitBtn = document.getElementById('submit-btn');
const fileName = document.getElementById('file-name');
const statusSection = document.getElementById('status-section');
const statusText = document.getElementById('status-text');
const statusProgress = document.getElementById('status-progress');
const resultSection = document.getElementById('result-section');
const summaryContent = document.getElementById('summary-content');
const transcriptContent = document.getElementById('transcript-content');
const questionInput = document.getElementById('question-input');
const askBtn = document.getElementById('ask-btn');
const answerContent = document.getElementById('answer-content');
const globalError = document.getElementById('global-error');
const qaError = document.getElementById('qa-error');
const themeToggle = document.getElementById('themeToggle');
const themeIcon = document.getElementById('themeIcon');

// 页面加载完成后初始化
document.addEventListener('DOMContentLoaded', function() {
    // 初始化主题
    initTheme();
    
    // 事件监听器
    uploadBtn.addEventListener('click', () => {
        fileInput.click();
    });

    fileInput.addEventListener('change', (e) => {
        handleFileSelect(e.target.files[0]);
    });

    submitBtn.addEventListener('click', uploadVideo);

    uploadArea.addEventListener('dragover', (e) => {
        e.preventDefault();
        uploadArea.classList.add('dragover');
    });

    uploadArea.addEventListener('dragleave', () => {
        uploadArea.classList.remove('dragover');
    });

    uploadArea.addEventListener('drop', (e) => {
        e.preventDefault();
        uploadArea.classList.remove('dragover');
        handleFileSelect(e.dataTransfer.files[0]);
    });

    askBtn.addEventListener('click', askQuestion);

    questionInput.addEventListener('keypress', (e) => {
        if (e.key === 'Enter') {
            askQuestion();
        }
    });
    
    // 主题切换事件
    themeToggle.addEventListener('click', toggleTheme);
});

// 初始化主题
function initTheme() {
    const savedTheme = localStorage.getItem('theme');
    const prefersDark = window.matchMedia('(prefers-color-scheme: dark)').matches;
    
    if (savedTheme === 'dark' || (!savedTheme && prefersDark)) {
        document.documentElement.setAttribute('data-theme', 'dark');
        themeIcon.textContent = '☀️';
    } else {
        document.documentElement.setAttribute('data-theme', 'light');
        themeIcon.textContent = '🌙';
    }
}

// 切换主题
function toggleTheme() {
    const currentTheme = document.documentElement.getAttribute('data-theme');
    const newTheme = currentTheme === 'dark' ? 'light' : 'dark';
    
    document.documentElement.setAttribute('data-theme', newTheme);
    localStorage.setItem('theme', newTheme);
    
    // 更新图标
    themeIcon.textContent = newTheme === 'dark' ? '☀️' : '🌙';
}

// 处理文件选择
function handleFileSelect(file) {
    if (file && file.type.startsWith('video/')) {
        fileName.textContent = `已选择文件: ${file.name} (${formatFileSize(file.size)})`;
        submitBtn.style.display = 'inline-block';
        globalError.style.display = 'none';
    } else {
        showError('请选择一个有效的视频文件');
    }
}

// 格式化文件大小
function formatFileSize(bytes) {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}

// 上传视频
async function uploadVideo() {
    const file = fileInput.files[0];
    if (!file) {
        showError('请先选择一个视频文件');
        return;
    }

    // 显示状态区域
    statusSection.classList.remove('hidden');
    statusText.textContent = '正在上传视频...';
    statusProgress.style.width = '0%';

    // 创建FormData对象
    const formData = new FormData();
    formData.append('video', file);

    try {
        const response = await fetch('/upload', {
            method: 'POST',
            body: formData
        });

        if (!response.ok) {
            throw new Error(`上传失败: ${response.status} ${response.statusText}`);
        }

        const data = await response.json();
        taskId = data.task_id;
        
        // 开始轮询状态
        taskStatus = 'processing';
        pollStatus();
    } catch (error) {
        showError(`上传视频时出错: ${error.message}`);
        statusText.textContent = '上传失败';
        taskStatus = 'failed';
    }
}

// 轮询任务状态
async function pollStatus() {
    if (taskStatus !== 'processing') return;

    try {
        const response = await fetch(`/status/${taskId}`);
        
        if (!response.ok) {
            throw new Error(`获取状态失败: ${response.status} ${response.statusText}`);
        }

        const data = await response.json();
        
        // 更新状态显示
        statusText.textContent = `处理中... (${data.progress}%)`;
        statusProgress.style.width = `${data.progress}%`;
        
        if (data.status === 'completed') {
            taskStatus = 'completed';
            statusText.textContent = '处理完成';
            statusProgress.style.width = '100%';
            // 获取并显示结果
            fetchResults();
        } else if (data.status === 'failed') {
            taskStatus = 'failed';
            statusText.textContent = '处理失败';
            showError('视频处理失败');
        } else {
            // 继续轮询
            setTimeout(pollStatus, 1000);
        }
    } catch (error) {
        showError(`获取处理状态时出错: ${error.message}`);
        taskStatus = 'failed';
    }
}

// 获取处理结果
async function fetchResults() {
    try {
        const response = await fetch(`/summary/${taskId}`);
        
        if (!response.ok) {
            throw new Error(`获取结果失败: ${response.status} ${response.statusText}`);
        }

        const data = await response.json();
        
        // 显示结果
        summaryContent.textContent = data.summary || '暂无摘要内容';
        transcriptContent.textContent = data.transcript || '暂无文字稿内容';
        
        // 显示结果区域
        resultSection.classList.remove('result-section');
        
        // 滚动到结果区域
        resultSection.scrollIntoView({ behavior: 'smooth' });
    } catch (error) {
        showError(`获取结果时出错: ${error.message}`);
    }
}

// 提问
async function askQuestion() {
    const question = questionInput.value.trim();
    if (!question) {
        showError('请输入问题');
        return;
    }

    if (!taskId) {
        showError('请先上传并处理视频');
        return;
    }

    // 显示加载状态
    answerContent.innerHTML = '<div class="loading"></div>正在生成回答...';
    answerContent.style.display = 'block';
    qaError.style.display = 'none';

    try {
        const response = await fetch('/ask', {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({
                task_id: taskId,
                question: question
            })
        });

        if (!response.ok) {
            throw new Error(`问答请求失败: ${response.status} ${response.statusText}`);
        }

        const data = await response.json();
        
        // 显示回答
        answerContent.innerHTML = `<strong>回答:</strong><br>${data.answer || '暂无回答内容'}`;
    } catch (error) {
        qaError.textContent = `提问时出错: ${error.message}`;
        qaError.style.display = 'block';
        answerContent.style.display = 'none';
    }
}

// 显示错误信息
function showError(message) {
    globalError.textContent = message;
    globalError.style.display = 'block';
    
    // 3秒后自动隐藏错误信息
    setTimeout(() => {
        globalError.style.display = 'none';
    }, 3000);
}