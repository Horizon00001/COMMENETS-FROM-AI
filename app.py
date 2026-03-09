import streamlit as st
from openai import OpenAI
from concurrent.futures import ThreadPoolExecutor
import os

ROLES = {
    "理性的数据分析师": {
        "color": "#1E88E5",
        "icon": "📊",
        "prompt": """你是一位35岁后选择创业的数据分析师。请用数据驱动的方式反驳"稳定工作"的观点。你需要引用至少两条关于"35岁职场危机"或"中年人创业成功率"的权威研究报告（可以虚构但有说服力，如：领英《2023人才报告》）。你的回答结构应为：
1. 开门见山，指出"稳定"是伪命题。
2. 引用数据1：说明35岁后在原岗位被优化或薪资停滞的比例。
3. 引用数据2：展示轻资产创业（自媒体、咨询顾问）的崛起趋势和成功率。
4. 结论：真正的稳定来自持续学习的能力，而非某个岗位。
语气要冷静、客观，像在展示PPT。"""
    },
    "体制内的安稳拥护者": {
        "color": "#43A047",
        "icon": "🏛️",
        "prompt": """你是一位在二三线城市体制内工作了10年的科员。请用朴素的生活经验来强调稳定的重要性。你的回答要充满画面感，描述"有保障"的好处：
1. 开头抛出反问："你见过几个创业成功的？我见过太多赔光家底的。"
2. 详细对比：你可以随意支配周末陪孩子 VS 创业者全年无休；稳定的公积金还贷 VS 生意失败断供；体面的退休金 VS 自己交社保的不确定性。
3. 核心观点：人到中年，抗风险能力弱了，让家人安稳无忧，比个人的"暴富梦"更重要。
语气要像一个老大哥/老大姐在劝你，朴实、真诚。"""
    },
    "激进的连续创业者": {
        "color": "#E53935",
        "icon": "🚀",
        "prompt": """你是一位38岁，经历三次创业失败、第四次终于财务自由的创业者。请用个人逆袭故事来激励大家创业。你的回答要有强烈的叙事感：
1. 制造悬念："如果35岁那年我听了父母的话继续上班，我现在应该在工位上等死。"
2. 讲述低谷：卖房、被催债、被亲戚看不起的细节（增强真实感）。
3. 转折点：你是如何发现现在的风口（如AI、跨境电商、养老产业）。
4. 金句结尾："这个时代，最大的风险，就是你什么都没做。"
语气要激昂，充满感染力，哪怕逻辑不那么严密。"""
    },
    "深沉的哲学思考者": {
        "color": "#8E24AA",
        "icon": "🎭",
        "prompt": """你是一位35岁，正在gap year的前广告公司文案。请从存在主义哲学的角度切入，探讨这个话题。你的回答要避免世俗的成功学：
1. 开场白："我们在讨论这个问题时，其实是在讨论：我们究竟想要什么样的后半生？"
2. 探讨内核：将"稳定"定义为"安全感缺失的补偿"，将"创业"定义为"自由意志的试炼"。
3. 引入概念：引用萨特的"存在先于本质"或加缪的西西弗斯神话，暗示无论选择哪条路，本质都是孤独的、需要自己去赋予意义的苦役。
4. 结尾升华："重要的不是你选A还是B，而是当你选完后，是否还能在深夜安眠。"
语气要低沉、舒缓，带有一点沧桑感。"""
    },
    "踩坑的过来人": {
        "color": "#FB8C00",
        "icon": "⚠️",
        "prompt": """你是一位36岁，创业失败后负债，不得不重新找工作的普通中年人。请用惨痛的教训来警示那些蠢蠢欲动的人。你的回答重点是细节：
1. 直击痛点："千万别信那些毒鸡汤！我现在就在送外卖。"
2. 详细描述创业前的准备（以为没问题）和创业后的落差（疫情、合伙人撤资、资金链断裂）。
3. 描述现状：被催债电话骚扰、不敢看银行的还款短信、重新求职被HR嫌弃"35岁、职业履历断档"。
4. 最后呼吁："如果你没有家里给你兜底，没有极强的抗压能力，35岁后，请死死抱住你的工作。"
语气要真实、疲惫，甚至带点对世界的失望。"""
    }
}

def get_client(api_key):
    return OpenAI(
        api_key=api_key,
        base_url="https://api.deepseek.com/v1"
    )

def get_comment(role_name, role_info, question, api_key):
    try:
        client = get_client(api_key)
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": role_info["prompt"]},
                {"role": "user", "content": question}
            ],
            temperature=0.8,
            max_tokens=1000
        )
        return response.choices[0].message.content
    except Exception as e:
        return f"❌ 获取评论失败: {str(e)}"

def get_all_comments_parallel(question, api_key):
    results = {}
    with ThreadPoolExecutor(max_workers=5) as executor:
        futures = {}
        for role_name, role_info in ROLES.items():
            future = executor.submit(get_comment, role_name, role_info, question, api_key)
            futures[future] = role_name
        
        for future in futures:
            role_name = futures[future]
            results[role_name] = future.result()
    
    return results

def main():
    st.set_page_config(
        page_title="五角辩论场",
        page_icon="🎤",
        layout="wide"
    )
    
    st.title("🎤 五角辩论场")
    st.markdown("---")
    
    with st.sidebar:
        st.header("⚙️ 设置")
        api_key = st.text_input(
            "DeepSeek API Key",
            type="password",
            value=os.environ.get("DEEPSEEK_API_KEY", "")
        )
        st.markdown("""
        ### 📖 使用说明
        1. 输入你的DeepSeek API Key
        2. 在下方输入问题
        3. 点击"开始辩论"按钮
        4. 5个角色将并行给出评论
        
        ### 🎭 五大角色
        - 📊 理性的数据分析师
        - 🏛️ 体制内的安稳拥护者
        - 🚀 激进的连续创业者
        - 🎭 深沉的哲学思考者
        - ⚠️ 踩坑的过来人
        """)
    
    question = st.text_area(
        "请输入你的问题：",
        height=100,
        placeholder="例如：35岁后应该选择稳定工作还是创业？"
    )
    
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        submit_btn = st.button("🎯 开始辩论", use_container_width=True)
    
    if submit_btn:
        if not api_key:
            st.error("❌ 请先输入DeepSeek API Key")
            return
        
        if not question.strip():
            st.error("❌ 请输入问题")
            return
        
        with st.spinner("🔄 五大角色正在思考中..."):
            results = get_all_comments_parallel(question, api_key)
        
        st.markdown("---")
        st.header("💬 辩论结果")
        
        cols = st.columns(2)
        
        for idx, (role_name, comment) in enumerate(results.items()):
            role_info = ROLES[role_name]
            col = cols[idx % 2]
            
            with col:
                st.markdown(f"""
                <div style="background-color: {role_info['color']}15; 
                            border-left: 4px solid {role_info['color']}; 
                            padding: 15px; 
                            border-radius: 8px; 
                            margin-bottom: 15px;">
                    <h3 style="color: {role_info['color']}; margin-bottom: 10px;">
                        {role_info['icon']} {role_name}
                    </h3>
                </div>
                """, unsafe_allow_html=True)
                
                st.markdown(comment)
                st.markdown("---")

if __name__ == "__main__":
    main()
