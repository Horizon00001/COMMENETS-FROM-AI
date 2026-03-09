import streamlit as st
from openai import OpenAI
import os
import json
import threading
import queue
from streamlit_sortables import sort_items

ROLES_FILE = "roles.json"

def load_roles():
    if os.path.exists(ROLES_FILE):
        with open(ROLES_FILE, "r", encoding="utf-8") as f:
            return json.load(f)
    return []

def save_roles(roles):
    with open(ROLES_FILE, "w", encoding="utf-8") as f:
        json.dump(roles, f, ensure_ascii=False, indent=4)

def get_client(api_key):
    return OpenAI(
        api_key=api_key,
        base_url="https://api.deepseek.com/v1"
    )

def get_comment_stream(role_info, question, api_key, temperature):
    try:
        client = get_client(api_key)
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=[
                {"role": "system", "content": role_info["prompt"]},
                {"role": "user", "content": question}
            ],
            temperature=temperature,
            max_tokens=1000,
            stream=True
        )
        for chunk in response:
            if chunk.choices[0].delta.content:
                yield chunk.choices[0].delta.content
    except Exception as e:
        yield f"❌ 获取评论失败: {str(e)}"

def role_management_page():
    st.header("🎭 角色管理")
    
    if "roles" not in st.session_state:
        st.session_state.roles = load_roles()
    
    roles = st.session_state.roles
    
    st.subheader("📋 当前角色列表")
    
    if not roles:
        st.info("暂无角色,请添加新角色")
    else:
        st.markdown("**拖动下方角色卡片可调整顺序:**")
        
        sorted_items = sort_items(
            [f"{role['icon']} {role['name']}" for role in roles],
            multi_containers=False
        )
        
        if sorted_items:
            new_order = []
            for item in sorted_items:
                icon = item.split()[0]
                name = ' '.join(item.split()[1:])
                for role in roles:
                    if role['name'] == name and role['icon'] == icon:
                        new_order.append(role)
                        break
            
            if new_order != roles:
                st.session_state.roles = new_order
                save_roles(new_order)
                st.success("✅ 角色顺序已更新!")
                st.rerun()
        
        st.markdown("---")
        
        for idx, role in enumerate(roles):
            with st.expander(f"{role['icon']} {role['name']}", expanded=False):
                col1, col2 = st.columns([3, 1])
                
                with col1:
                    st.markdown(f"**颜色:** `{role['color']}`")
                
                with col2:
                    if st.button("🗑️ 删除", key=f"delete_{role['name']}"):
                        roles.pop(idx)
                        save_roles(roles)
                        st.success(f"已删除角色: {role['name']}")
                        st.rerun()
                
                edited_prompt = st.text_area(
                    "角色提示词",
                    value=role["prompt"],
                    height=200,
                    key=f"prompt_{role['name']}"
                )
                
                if edited_prompt != role["prompt"]:
                    if st.button("💾 保存修改", key=f"save_{role['name']}"):
                        roles[idx]["prompt"] = edited_prompt
                        save_roles(roles)
                        st.success(f"已更新角色: {role['name']}")
                        st.rerun()
    
    st.markdown("---")
    st.subheader("➕ 添加新角色")
    
    editing_role_name = st.session_state.get("editing_role", None)
    editing_role = None
    
    if editing_role_name:
        for role in roles:
            if role['name'] == editing_role_name:
                editing_role = role
                break
    
    if editing_role:
        default_name = editing_role['name']
        default_icon = editing_role['icon']
        default_color = editing_role['color']
        default_prompt = editing_role['prompt']
        button_text = "💾 保存修改"
    else:
        default_name = ""
        default_icon = "🤖"
        default_color = "#2196F3"
        default_prompt = ""
        button_text = "➕ 添加角色"
    
    with st.form("role_form", clear_on_submit=False):
        new_name = st.text_input("角色名称", value=default_name, max_chars=20)
        new_icon = st.text_input("角色图标", value=default_icon, max_chars=4)
        
        color_options = {
            "蓝色": "#1E88E5",
            "绿色": "#43A047",
            "红色": "#E53935",
            "紫色": "#8E24AA",
            "橙色": "#FB8C00",
            "青色": "#00ACC1",
            "粉色": "#EC407A",
            "深蓝": "#3949AB",
            "棕色": "#6D4C41",
            "灰色": "#546E7A"
        }
        
        color_name = st.selectbox(
            "角色颜色",
            options=list(color_options.keys()),
            index=list(color_options.values()).index(default_color) if default_color in color_options.values() else 0
        )
        new_color = color_options[color_name]
        
        new_prompt = st.text_area(
            "角色提示词",
            value=default_prompt,
            height=200,
            placeholder="请输入角色的详细提示词..."
        )
        
        col1, col2 = st.columns(2)
        with col1:
            submitted = st.form_submit_button(button_text, use_container_width=True)
        with col2:
            if editing_role:
                if st.form_submit_button("❌ 取消编辑", use_container_width=True):
                    st.session_state.editing_role = None
                    st.rerun()
        
        if submitted:
            if not new_name.strip():
                st.error("请输入角色名称")
            elif not new_prompt.strip():
                st.error("请输入角色提示词")
            else:
                new_role = {
                    "name": new_name,
                    "color": new_color,
                    "icon": new_icon,
                    "prompt": new_prompt
                }
                
                if editing_role:
                    for idx, role in enumerate(roles):
                        if role['name'] == editing_role_name:
                            roles[idx] = new_role
                            break
                    st.session_state.editing_role = None
                    st.success(f"已更新角色: {new_name}")
                else:
                    roles.append(new_role)
                    st.success(f"已添加角色: {new_name}")
                
                save_roles(roles)
                st.rerun()

def fetch_role_comments(role, question, api_key, temperature, result_queue):
    try:
        for chunk in get_comment_stream(role, question, api_key, temperature):
            result_queue.put((role['name'], chunk))
        result_queue.put((role['name'], None))
    except Exception as e:
        result_queue.put((role['name'], f"❌ 获取评论失败: {str(e)}"))
        result_queue.put((role['name'], None))

def debate_page(roles):
    st.title("🎤 五角辩论场")
    st.markdown("---")
    
    if not roles:
        st.warning("⚠️ 暂无角色,请先在「角色管理」页面添加角色")
        return
    
    question = st.text_area(
        "请输入你的问题:",
        height=100,
        placeholder=""
    )
    
    col1, col2, col3 = st.columns([1, 1, 1])
    with col2:
        submit_btn = st.button("🎯 开始辩论", use_container_width=True)
    
    if submit_btn:
        if not question.strip():
            st.error("❌ 请输入问题")
            return
        
        st.markdown("---")
        st.header("💬 辩论结果")
        
        placeholders = {}
        contents = {}
        
        for idx, role in enumerate(roles):
            st.markdown(f"""
            <div style="background-color: {role['color']}15; 
                        border-left: 4px solid {role['color']}; 
                        padding: 15px; 
                        border-radius: 8px; 
                        margin-bottom: 15px;">
                <h3 style="color: {role['color']}; margin-bottom: 10px;">
                    {role['icon']} {role['name']}
                </h3>
            </div>
            """, unsafe_allow_html=True)
            placeholders[role['name']] = st.empty()
            contents[role['name']] = ""
            st.markdown("---")
        
        result_queue = queue.Queue()
        threads = []
        
        for role in roles:
            thread = threading.Thread(
                target=fetch_role_comments,
                args=(role, question, st.session_state.api_key, st.session_state.temperature, result_queue)
            )
            thread.start()
            threads.append(thread)
        
        completed_roles = set()
        while len(completed_roles) < len(roles):
            role_name, chunk = result_queue.get()
            if chunk is None:
                completed_roles.add(role_name)
            else:
                contents[role_name] += chunk
                placeholders[role_name].markdown(contents[role_name])
        
        for thread in threads:
            thread.join()

def main():
    st.set_page_config(
        page_title="五角辩论场",
        page_icon="🎤",
        layout="wide"
    )
    
    if "roles" not in st.session_state:
        st.session_state.roles = load_roles()
    
    with st.sidebar:
        st.header("⚙️ 设置")
        st.session_state.api_key = st.text_input(
            "DeepSeek API Key",
            type="password",
            value=st.session_state.get("api_key", os.environ.get("DEEPSEEK_API_KEY", ""))
        )
        
        st.markdown("---")
        st.session_state.temperature = st.slider(
            "🌡️ 温度",
            min_value=0.0,
            max_value=2.0,
            value=st.session_state.get("temperature", 0.8),
            step=0.1,
            help="温度越高，回答越有创意；温度越低，回答越稳定"
        )
        
        st.markdown("---")
        page = st.radio(
            "📍 导航",
            ["💬 开始辩论", "🎭 角色管理"],
            label_visibility="collapsed"
        )
        
        st.markdown("---")
        st.markdown("### 📖 使用说明")
        st.markdown("""
        1. 输入DeepSeek API Key
        2. 在「角色管理」添加/编辑角色
        3. 拖动角色卡片调整顺序
        4. 在「开始辩论」输入问题
        5. 点击按钮获取评论
        """)
        
        roles = st.session_state.roles
        if roles:
            st.markdown("---")
            st.markdown(f"### 🎭 当前角色 ({len(roles)}个)")
            for role in roles:
                st.markdown(f"- {role['icon']} {role['name']}")
    
    if page == "🎭 角色管理":
        role_management_page()
    else:
        debate_page(st.session_state.roles)

if __name__ == "__main__":
    main()
