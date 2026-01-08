// ⚠️ 关键配置：替换为你的 Vercel 后端地址
// 第一步先填空字符串，等Vercel部署好后，回来填入类似 "https://your-project.vercel.app"
const API_BASE_URL = "https://your-vercel-project-name.vercel.app"; 

const chatBox = document.getElementById('chatBox');
const userInput = document.getElementById('userInput');
const sendBtn = document.getElementById('sendBtn');

// 允许回车发送
userInput.addEventListener('keypress', function (e) {
    if (e.key === 'Enter') sendMessage();
});

async function sendMessage() {
    const text = userInput.value.trim();
    if (!text) return;

    if (API_BASE_URL === "" || API_BASE_URL.includes("your-vercel-project")) {
        alert("请先部署后端，并在 app.js 中配置 API_BASE_URL！");
        return;
    }

    // 1. 显示用户消息
    appendMessage(text, 'user-message');
    userInput.value = '';
    
    // 2. 显示加载状态
    const loadingId = 'loading-' + Date.now();
    appendLoading(loadingId);
    sendBtn.disabled = true;

    try {
        // 3. 发送请求给后端
        const response = await fetch(`${API_BASE_URL}/api/query`, {
            method: 'POST',
            headers: {
                'Content-Type': 'application/json'
            },
            body: JSON.stringify({ question: text })
        });

        if (!response.ok) {
            throw new Error(`网络错误: ${response.status}`);
        }

        const data = await response.json();
        
        // 4. 移除加载，显示AI回答
        removeElement(loadingId);
        appendMessage(data.answer, 'ai-message');

    } catch (error) {
        removeElement(loadingId);
        appendMessage(`出错啦: ${error.message}`, 'ai-message');
        console.error(error);
    } finally {
        sendBtn.disabled = false;
    }
}

function appendMessage(text, className) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ${className}`;
    msgDiv.innerHTML = `<div class="bubble">${text}</div>`; // 注意：此处未做XSS过滤，生产环境建议处理
    chatBox.appendChild(msgDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
}

function appendLoading(id) {
    const msgDiv = document.createElement('div');
    msgDiv.className = `message ai-message`;
    msgDiv.id = id;
    msgDiv.innerHTML = `<div class="bubble"><span class="loading"></span> 思考中...</div>`;
    chatBox.appendChild(msgDiv);
    chatBox.scrollTop = chatBox.scrollHeight;
}

function removeElement(id) {
    const el = document.getElementById(id);
    if (el) el.remove();
}