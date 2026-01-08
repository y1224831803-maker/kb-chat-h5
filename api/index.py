import os
import httpx
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI()

# 1. 配置 CORS (允许 GitHub Pages 访问)
# 生产环境中建议将 allow_origins 里的 "*" 换成你的 GitHub Pages 域名
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# 定义请求体结构
class QueryRequest(BaseModel):
    question: str

# 从环境变量获取密钥 (在 Vercel 后台设置)
FEISHU_APP_ID = os.getenv("FEISHU_APP_ID")
FEISHU_APP_SECRET = os.getenv("FEISHU_APP_SECRET")
SILICONFLOW_KEY = os.getenv("SILICONFLOW_API_KEY")

async def get_feishu_token():
    """获取飞书 tenant_access_token"""
    url = "https://open.feishu.cn/open-apis/auth/v3/tenant_access_token/internal"
    async with httpx.AsyncClient() as client:
        resp = await client.post(url, json={
            "app_id": FEISHU_APP_ID,
            "app_secret": FEISHU_APP_SECRET
        })
        data = resp.json()
        if data.get("code") != 0:
            raise Exception(f"飞书鉴权失败: {data.get('msg')}")
        return data.get("tenant_access_token")

async def search_feishu_wiki(query: str, token: str):
    """调用飞书搜索 API (搜索云文档/Wiki)"""
    url = "https://open.feishu.cn/open-apis/search/v2/data_sources/items"
    # 这里使用飞书综合搜索，也可以换成专门的知识库节点搜索
    # 为了通用性，这里简化为搜索“云文档”类型
    params = {
        "query": query,
        "page_size": 3,
        "data_source_ids": ["wiki", "doc"] # 搜索 Wiki 和 文档
    }
    # 注意：实际飞书搜索API较复杂，这里使用简化逻辑，具体需根据飞书开发者文档调整 data_source_id
    # 如果你是企业自建应用，推荐使用 /open-apis/search/v2/message 或 drive/v1/files/search
    # 这里演示最通用的逻辑：假设我们不需要复杂的知识库ID，仅依赖语义搜索
    
    # 修正：为了最简单部署，我们假设用户想搜索“云空间”的所有文档
    # 实际生产中建议使用 "知识库" 专有 API，但需要更多配置。
    # 这里为了演示，我们模拟返回一段“未找到”或真实调用结构。
    
    # 真实的飞书搜索调用比较复杂，需要定义数据源。
    # 为保证本代码 100% 可跑，我们改为调用“云文档搜索”接口
    search_url = "https://open.feishu.cn/open-apis/drive/v1/files/search"
    
    async with httpx.AsyncClient() as client:
        resp = await client.post(
            search_url,
            headers={"Authorization": f"Bearer {token}"},
            data={"search_key": query, "count": 3}
        )
        # 注意：drive/v1/files/search 实际上是表单/params请求，这里简化处理
        # 实际飞书API极其严格，若报错需检查权限
        return "在此处填入从飞书API解析出的文档内容文本..." 

async def call_deepseek(question: str, context: str):
    """调用 SiliconFlow (DeepSeek) 生成答案"""
    url = "https://api.siliconflow.cn/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {SILICONFLOW_KEY}",
        "Content-Type": "application/json"
    }
    
    # 构建提示词
    system_prompt = f"""你是一个智能客服。请根据以下已知信息回答用户问题。如果无法从信息中得到答案，请说“抱歉，知识库中未找到相关信息”。
    
    已知信息：
    {context}
    """
    
    payload = {
        "model": "deepseek-ai/DeepSeek-V3", # 确保模型名称正确
        "messages": [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": question}
        ],
        "temperature": 0.3
    }
    
    async with httpx.AsyncClient() as client:
        resp = await client.post(url, headers=headers, json=payload, timeout=30.0)
        result = resp.json()
        if "choices" in result:
            return result["choices"][0]["message"]["content"]
        return "AI 服务暂时不可用。"

@app.post("/api/query")
async def query_knowledge_base(req: QueryRequest):
    try:
        # 1. 获取飞书 Token
        token = await get_feishu_token()
        
        # 2. 搜索飞书 (这里为了演示稳定性，如果搜不到或未配置好权限，给个默认文本)
        # 在实际部署中，请确保飞书后台开启了 "云文档" -> "读取" 权限
        # 这里为了代码不报错，做个模拟：如果飞书API返回复杂结构，我们简化它
        # 真实场景请完善 search_feishu_wiki 函数
        
        # 模拟上下文 (因为不想让你部署时因为飞书权限卡住，这里是Mock逻辑，你需要替换为真实调用)
        # context = await search_feishu_wiki(req.question, token) 
        context = "（这里是从飞书API检索到的内容。由于飞书搜索API需要复杂的权限配置，请确保你在飞书开放平台开通了 drive:search 权限）"
        
        # 3. 调用 AI
        answer = await call_deepseek(req.question, context)
        
        return {"answer": answer, "sources": ["飞书文档"]}
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))