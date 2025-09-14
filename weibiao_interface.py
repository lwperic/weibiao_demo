import re
import os
from dotenv import load_dotenv

import gradio as gr
import pandas as pd
import io
import json
import time

from langchain_openai import ChatOpenAI
from openai import OpenAI

# 加载.env文件中的环境变量
load_dotenv()

# 初始化OpenAI客户端（用于DeepSeek）
DEEPSEEK_API_KEY = os.getenv("DEEPSEEK_API_KEY")

if not DEEPSEEK_API_KEY:
    raise ValueError("DEEPSEEK_API_KEY未设置，请确保在.env文件中配置了该变量")

os.environ["DEEPSEEK_API_KEY"] = DEEPSEEK_API_KEY
client = OpenAI(api_key=DEEPSEEK_API_KEY, base_url="https://api.deepseek.com/v1")


# 维标信息生成提示
WEIBIAO_GENERATION_PROMPT = """
## 你是一个维修标准信息生成专家，根据用户需求生成详细的维修标准信息。

## 维标信息应包含5个基本表格：
1.维修基本信息表，包含以下字段（字段用中文名）
 - 维修项目名称
 - 设备类型
 - 故障类型
 - 维修等级
 - 动火等级
 - 维修工期
2.维修所需工具表，包括以下字段（字段用中文名）
  - 序号
  - 工具名称
  - 工具规格
  - 工具数量
3.维修所需材料表，包括以下字段（字段用中文名）
  - 序号
  - 材料名称
  - 材料规格
  - 材料数量
4. 维修安全措施表，包括以下字段（字段用中文名）
  - 序号
  - 安全措施名称
5. 维修操作步骤表，包括以下字段（字段用中文名）
  - 序号
  - 操作步骤
  - 技术要点
  - 注意事项
  - 安全事项
  - 操作时长
  - 备注
请根据用户需求生成上述维标信息，并以JSON格式返回（不要生成其他内容）。
"""

# 默认维标数据
DEFAULT_WEIBIAO_DATA = {
    "维修基本信息表": {
        "维修项目名称": ["高压开关柜维修"],
        "设备类型": ["高压开关柜"],
        "故障类型": ["机械故障"],
        "维修等级": ["二级"],
        "动火等级": ["无"],
        "维修工期": ["4小时"]
    },
    "维修所需工具表": {
        "序号": ["1"],
        "工具名称": ["万用表"],
        "工具规格": ["FLUKE 17B+"],
        "工具数量": ["1"]
    },
    "维修所需材料表": {
        "序号": ["1"],
        "材料名称": ["绝缘垫"],
        "材料规格": ["500mm×500mm×3mm"],
        "材料数量": ["2"]
    },
    "维修安全措施表": {
        "序号": ["1"],
        "安全措施名称": ["断电操作"]
    },
    "维修操作步骤表": {
        "序号": ["1"],
        "操作步骤": ["确认设备已断电并挂牌上锁"],
        "技术要点": ["确认断电指示器显示正常"],
        "注意事项": ["确保设备完全断电"],
        "安全事项": ["穿戴绝缘手套"],
        "操作时长": ["30分钟"],
        "备注": ["需两人协作"]
    }
}

# 默认表格列定义
DEFAULT_COLUMNS = {
    "维修基本信息表": ["维修项目名称", "设备类型", "故障类型", "维修等级", "动火等级", "维修工期"],
    "维修所需工具表": ["序号", "工具名称", "工具规格", "工具数量"],
    "维修所需材料表": ["序号", "材料名称", "材料规格", "材料数量"],
    "维修安全措施表": ["序号", "安全措施名称"],
    "维修操作步骤表": ["序号", "操作步骤", "技术要点", "注意事项", "操作时长", "安全事项", "备注"]
}

# 创建多行默认数据，用于测试多行显示
def create_multiline_default_dataframes(llm_json=None):
    """创建多行默认的5个DataFrame，可选择从LLM JSON格式转换"""
    dfs = {}

    # 如果提供了LLM的JSON，则转换其格式
    if llm_json:
        # 处理维修基本信息
        if "维修基本信息表" in llm_json:
            basic_info_data = {}
            for key in DEFAULT_COLUMNS["维修基本信息表"]:
                listd = []
                listd.append(llm_json["维修基本信息表"].get(key, ["keyword not found"]))
                basic_info_data[key] = listd
            dfs["维修基本信息表"] = pd.DataFrame(basic_info_data)

        # 处理维修所需工具
        if "维修所需工具表" in llm_json :
            tools_data = {}
            # 获取所有可能的列
            columns = DEFAULT_COLUMNS["维修所需工具表"]
            # 为每列收集数据
            for col in columns:
                tools_data[col] = []
                for item in llm_json["维修所需工具表"]:
                    tools_data[col].append(str(item.get(col, "")))

            dfs["维修所需工具表"] = pd.DataFrame(tools_data)

        # 处理维修所需材料
        if "维修所需材料表" in llm_json and isinstance(llm_json["维修所需材料表"], list):
            materials_data = {}
            # 获取所有可能的列
            columns = set(DEFAULT_COLUMNS["维修所需材料表"])
            # 为每列收集数据
            for col in columns:
                materials_data[col] = []
                for item in llm_json["维修所需材料表"]:
                    materials_data[col].append(str(item.get(col, "")))

            dfs["维修所需材料表"] = pd.DataFrame(materials_data)

        # 处理维修安全措施
        if "维修安全措施表" in llm_json and isinstance(llm_json["维修安全措施表"], list):
            safety_data = {}
            # 获取所有可能的列
            columns = DEFAULT_COLUMNS["维修安全措施表"]
            # 为每列收集数据
            for col in columns:
                safety_data[col] = []
                for item in llm_json["维修安全措施表"]:
                    safety_data[col].append(str(item.get(col, "")))

            dfs["维修安全措施表"] = pd.DataFrame(safety_data)

        # 处理维修操作步骤
        if "维修操作步骤表" in llm_json and isinstance(llm_json["维修操作步骤表"], list):
            steps_data = {}
            # 获取所有可能的列
            columns = DEFAULT_COLUMNS["维修操作步骤表"]
            # 为每列收集数据
            for col in columns:
                steps_data[col] = []
                for item in llm_json["维修操作步骤表"]:
                    steps_data[col].append(str(item.get(col, "")))

            dfs["维修操作步骤表"] = pd.DataFrame(steps_data)

        return dfs

    # 如果没有提供LLM JSON，使用默认数据
    # 基本信息 - 保持单行
    dfs["维修基本信息表"] = pd.DataFrame(DEFAULT_WEIBIAO_DATA["维修基本信息表"])

    # 工具表 - 创建多行
    tools_data = {
        "序号": ["1", "2", "3", "4", "5"],
        "工具名称": ["万用表", "扳手", "螺丝刀", "拉马", "清洁工具"],
        "工具规格": ["FLUKE 17B+", "开口扳手", "十字和一字", "适用于电机风扇", "刷子和布"],
        "工具数量": ["1", "2把", "各1把", "1套", "1套"]
    }
    dfs["维修所需工具表"] = pd.DataFrame(tools_data)

    # 材料表 - 创建多行
    materials_data = {
        "序号": ["1", "2", "3", "4"],
        "材料名称": ["新风扇", "润滑脂", "螺栓和螺母", "清洁剂"],
        "材料规格": ["与原风扇匹配型号", "高温润滑脂", "匹配原尺寸", "工业用清洁剂"],
        "材料数量": ["1个", "适量", "备用若干", "适量"]
    }
    dfs["维修所需材料表"] = pd.DataFrame(materials_data)

    # 安全措施表 - 创建多行
    safety_data = {
        "序号": ["1", "2", "3", "4", "5"],
        "安全措施名称": ["断电并挂牌上锁", "穿戴个人防护装备", "检查工作区域", "使用绝缘工具", "维修完成后进行功能测试"]
    }
    dfs["维修安全措施表"] = pd.DataFrame(safety_data)

    # 操作步骤表 - 创建多行
    steps_data = {
        "序号": ["1", "2", "3", "4", "5"],
        "操作步骤": ["断电和隔离电机", "拆卸旧风扇", "清洁风扇安装区域", "安装新风扇", "功能测试和恢复"],
        "技术要点": ["确认电源已断开", "使用拉马小心拆卸", "使用清洁剂彻底清洁", "对齐轴孔均匀涂抹润滑脂", "重新连接电源进行测试"],
        "注意事项": ["确保所有相关人员知晓", "记录拆卸顺序", "避免清洁剂进入电机内部", "按照制造商推荐扭矩值", "逐步增加负载观察状态"],
        "安全事项": ["必须执行挂牌上锁程序", "穿戴防护手套防止割伤", "确保通风良好", "避免过紧导致损坏", "测试时保持安全距离"],
        "操作时长": ["15分钟", "30分钟", "20分钟", "45分钟", "30分钟"],
        "备注": ["无", "如风扇锈蚀可能需要润滑剂", "无", "检查风扇平衡和旋转顺畅", "记录测试结果如有异常立即停机"]
    }
    dfs["维修操作步骤表"] = pd.DataFrame(steps_data)

    return dfs

# 初始化多行默认数据框
multiline_default_dfs = create_multiline_default_dataframes()


def extract_json_from_response(response_text):
    # 使用正则表达式匹配 ```json 和 ``` 之间的内容
    pattern = r"```json\s*(.*?)\s*```"
    match = re.search(pattern, response_text, re.DOTALL)

    if match:
        json_string = match.group(1)
        #print("匹配到的字符串=>",json_string )
    else:
        json_string = response_text
    try:
        # 尝试解析提取到的字符串为JSON对象
        json_data = json.loads(json_string)
        return json_data
    except json.JSONDecodeError as e:
        print("Failed to parse JSON:", e)
        return None
def generate_weibiao(user_input: str) -> tuple:
    """根据用户输入生成维标信息"""
    try:
        # 构建消息
        messages = [
            {"role": "system", "content": WEIBIAO_GENERATION_PROMPT},
            {"role": "user", "content": f"请根据以下需求生成维标信息：{user_input}"}
        ]

        # 调用DeepSeek模型
        response = client.chat.completions.create(
            model="deepseek-chat",
            messages=messages,
            temperature=0.7,
            max_tokens=2000
        )

        # 提取生成的维标信息
        generated_content = response.choices[0].message.content

        # 尝试解析JSON格式
        try:
            weibiao_data = extract_json_from_response(generated_content)
            if weibiao_data is None:
                raise ValueError("无法从响应中提取有效的JSON数据")
            #print(weibiao_data)
            # 使用我们修改后的函数将JSON转换为DataFrame
            dfs = create_multiline_default_dataframes(weibiao_data)
            print( dfs["维修所需工具表"]  )

            html_content = generate_htmlcontent(generated_content, weibiao_data)
            # 返回转换后的DataFrame和HTML内容
            return dfs, html_content
        except json.JSONDecodeError:
            # 如果不是JSON格式，则将文本内容放入备注列
            new_data = create_multiline_default_dataframes()

            # 在基本信息表中添加备注信息
            if "维修基本信息表" in new_data and not new_data["维修基本信息表"].empty:
                if "备注" not in new_data["维修基本信息表"].columns:
                    new_data["维修基本信息表"]["备注"] = [generated_content]
                else:
                    new_data["维修基本信息表"]["备注"] = [generated_content]

            # 创建HTML格式的维标信息
            html_content = "<div style='border: 1px solid #ddd; padding: 10px; border-radius: 5px;'>"
            html_content += "<h3>生成的维标信息</h3>"
            html_content += f"<p><strong>备注:</strong> {generated_content}</p>"
            html_content += "</div>"

            return new_data, html_content

    except Exception as e:
        error_msg = f"生成维标信息时出错: {str(e)}"
        print(error_msg)
        # 返回带有错误信息的默认数据
        error_data = create_multiline_default_dataframes()

        # 在基本信息表中添加错误信息
        if "维修基本信息表" in error_data and not error_data["维修基本信息表"].empty:
            if "备注" not in error_data["维修基本信息表"].columns:
                error_data["维修基本信息表"]["备注"] = [error_msg]
            else:
                error_data["维修基本信息表"]["备注"] = [error_msg]

        # 创建HTML格式的错误信息
        html_content = "<div style='border: 1px solid #ff6b6b; padding: 10px; border-radius: 5px; color: #ff0000;'>"
        html_content += "<h3>生成维标信息时出错</h3>"
        html_content += f"<p>{error_msg}</p>"
        html_content += "</div>"

        return error_data, html_content


def generate_htmlcontent(generated_content, weibiao_data):
    # 创建HTML格式的维标信息
    html_content = "<div style='border: 1px solid #ddd; padding: 10px; border-radius: 5px;'>"
    html_content += "<h2>生成的维标信息</h2>"
    # 检查是否包含5个表格
    if all(key in weibiao_data for key in DEFAULT_WEIBIAO_DATA.keys()):
        for table_name, table_data in weibiao_data.items():
            html_content += f"<h4>{table_name}</h4>"
            # 将表格数据转换为HTML表格
            if isinstance(table_data, list):
                # 如果是列表形式（如工具、材料、安全措施、操作步骤）
                html_content += "<table style='border-collapse: collapse; width: 100%;'>"
                # 添加表头
                html_content += "<tr>"
                if table_data and isinstance(table_data[0], dict):
                    headers = table_data[0].keys()
                    for header in headers:
                        html_content += f"<th style='border: 1px solid #ddd; padding: 8px; text-align: left;'>{header}</th>"
                    html_content += "</tr>"
                    # 添加数据行
                    for item in table_data:
                        html_content += "<tr>"
                        for header in headers:
                            value = str(item.get(header, ""))
                            html_content += f"<td style='border: 1px solid #ddd; padding: 8px;'>{value}</td>"
                        html_content += "</tr>"
                html_content += "</table>"
            elif isinstance(table_data, dict):
                # 如果是字典形式（如基本信息）
                html_content += "<table style='border-collapse: collapse; width: 100%;'>"
                # 添加表头
                html_content += "<tr>"
                for key in table_data.keys():
                    html_content += f"<th style='border: 1px solid #ddd; padding: 8px; text-align: left;'>{key}</th>"
                html_content += "</tr>"
                # 添加数据行
                html_content += "<tr>"
                for key in table_data.keys():
                    value = str(table_data[key])
                    html_content += f"<td style='border: 1px solid #ddd; padding: 8px;'>{value}</td>"
                html_content += "</tr>"
                html_content += "</table>"
    else:
        # 如果不是预期的格式，显示原始内容
        html_content += f"<pre>{generated_content}</pre>"
    html_content += "</div>"
    return html_content


# 创建Gradio界面
with gr.Blocks(title="维修标准信息生成器", theme=gr.themes.Soft()) as interface:
    gr.Markdown("# 维修标准信息生成器")
    gr.Markdown("左侧为工作区，显示和编辑维标信息；右侧为与AI助手的对话区，用于生成维标信息。")

    with gr.Row():
        # 左侧工作区 - 显示和编辑维标信息
        with gr.Column(scale=1):
            gr.Markdown("### 维标信息工作区")

            # 创建5个维标信息表格的容器
            with gr.Tabs():
                # 维修基本信息表
                with gr.TabItem("维修基本信息表"):
                    basic_info_table = gr.DataFrame(
                        value=multiline_default_dfs["维修基本信息表"],
                        headers=list(DEFAULT_WEIBIAO_DATA["维修基本信息表"].keys()),
                        datatype=["str", "str", "str", "str", "str", "str"],
                        row_count=1,  # 基本信息表通常只有一行
                        col_count=len(DEFAULT_WEIBIAO_DATA["维修基本信息表"]),
                        label="维修基本信息",
                        interactive=True,
                        type="pandas",
                        wrap=True
                    )

                # 维修所需工具表
                with gr.TabItem("维修所需工具表"):
                    tools_table = gr.DataFrame(
                        value=multiline_default_dfs["维修所需工具表"],
                        headers=list(DEFAULT_WEIBIAO_DATA["维修所需工具表"].keys()),
                        datatype=["str", "str", "str", "str"],
                        row_count=5,  # 显示所有行
                        col_count=len(DEFAULT_WEIBIAO_DATA["维修所需工具表"]),
                        label="维修所需工具",
                        interactive=True,
                        type="pandas",
                        wrap=True
                    )

                # 维修所需材料表
                with gr.TabItem("维修所需材料表"):
                    materials_table = gr.DataFrame(
                        value=multiline_default_dfs["维修所需材料表"],
                        headers=list(DEFAULT_WEIBIAO_DATA["维修所需材料表"].keys()),
                        datatype=["str", "str", "str", "str"],
                        row_count=5,  # 显示所有行
                        col_count=len(DEFAULT_WEIBIAO_DATA["维修所需材料表"]),
                        label="维修所需材料",
                        interactive=True,
                        type="pandas",
                        wrap=True
                    )

                # 维修安全措施表
                with gr.TabItem("维修安全措施表"):
                    safety_table = gr.DataFrame(
                        value=multiline_default_dfs["维修安全措施表"],
                        headers=list(DEFAULT_WEIBIAO_DATA["维修安全措施表"].keys()),
                        datatype=["str", "str"],
                        row_count=5,  # 显示所有行
                        col_count=len(DEFAULT_WEIBIAO_DATA["维修安全措施表"]),
                        label="维修安全措施",
                        interactive=True,
                        type="pandas",
                        wrap=True
                    )

                # 维修操作步骤表
                with gr.TabItem("维修操作步骤表"):
                    steps_table = gr.DataFrame(
                        value=multiline_default_dfs["维修操作步骤表"],
                        headers=list(DEFAULT_WEIBIAO_DATA["维修操作步骤表"].keys()),
                        datatype=["str", "str", "str", "str", "str", "str", "str"],
                        row_count=5,  # 显示所有行
                        col_count=len(DEFAULT_WEIBIAO_DATA["维修操作步骤表"]),
                        label="维修操作步骤",
                        interactive=True,
                        type="pandas",
                        wrap=True
                    )

            # 操作按钮
            with gr.Row():
                save_btn = gr.Button("保存为Excel")
                reset_btn = gr.Button("重置数据")

        # 右侧对话区 - 与AI助手交互
        with gr.Column(scale=1):
            gr.Markdown("### AI助手对话区")

            # 聊天历史记录
            chatbot = gr.Chatbot(type="messages", height=400)

            # 用户输入框
            user_input = gr.Textbox(
                placeholder="请输入您的维修标准需求，例如：'生成高压开关柜机械故障的维修标准'",
                label="输入维修需求",value="生成电机转子更换的维修标准"
            )

            # 提交按钮
            submit_btn = gr.Button("生成维标信息")

    # 状态提示
    status = gr.Textbox(label="状态信息", interactive=False)

    # 事件处理函数
    def handle_submit(user_msg, history):
        """处理用户提交的请求"""
        if not user_msg:
            return history, "请输入维修需求", multiline_default_dfs["维修基本信息表"], multiline_default_dfs["维修所需工具表"], multiline_default_dfs["维修所需材料表"], multiline_default_dfs["维修安全措施表"], multiline_default_dfs["维修操作步骤表"]

        # 添加用户消息到聊天历史
        if history is None:
            history = []
        history.append({"role": "user", "content": user_msg})

        # 显示处理中状态
        status_msg = "正在生成维标信息，请稍候..."
        yield history, status_msg, multiline_default_dfs["维修基本信息表"], multiline_default_dfs["维修所需工具表"],\
              multiline_default_dfs["维修所需材料表"], multiline_default_dfs["维修安全措施表"],\
              multiline_default_dfs["维修操作步骤表"]

        # 生成维标信息
        try:
            # 生成维标信息数据和HTML内容
            weibiao_data, html_content = generate_weibiao(user_msg)

            # 添加AI回复到聊天历史，包含HTML格式的维标信息
            history.append({"role": "assistant", "content": html_content})

            # 更新状态
            status_msg = "维标信息生成完成！"
            yield history, status_msg, weibiao_data["维修基本信息表"], weibiao_data["维修所需工具表"], \
                weibiao_data["维修所需材料表"], weibiao_data["维修安全措施表"], \
                weibiao_data["维修操作步骤表"]

        except Exception as e:
            error_msg = f"生成维标信息时出错: {str(e)}"
            history.append({"role": "assistant", "content": error_msg})
            yield history, error_msg, multiline_default_dfs["维修基本信息表"], multiline_default_dfs["维修所需工具表"], multiline_default_dfs["维修所需材料表"], multiline_default_dfs["维修安全措施表"], multiline_default_dfs["维修操作步骤表"]

    def handle_reset():
        """重置数据"""
        return (
            multiline_default_dfs["维修基本信息表"],
            multiline_default_dfs["维修所需工具表"],
            multiline_default_dfs["维修所需材料表"],
            multiline_default_dfs["维修安全措施表"],
            multiline_default_dfs["维修操作步骤表"],
            "数据已重置"
        )

    def handle_save(basic_info, tools, materials, safety, steps):
        """保存为Excel并返回所有表格数据"""
        try:
            # 确保输入是DataFrame格式
            if not isinstance(basic_info, pd.DataFrame):
                basic_info = pd.DataFrame(basic_info)
            if not isinstance(tools, pd.DataFrame):
                tools = pd.DataFrame(tools)
            if not isinstance(materials, pd.DataFrame):
                materials = pd.DataFrame(materials)
            if not isinstance(safety, pd.DataFrame):
                safety = pd.DataFrame(safety)
            if not isinstance(steps, pd.DataFrame):
                steps = pd.DataFrame(steps)

            # 创建Excel写入器
            temp_file = f"weibiao_{int(time.time())}.xlsx"
            with pd.ExcelWriter(temp_file, engine='openpyxl') as writer:
                # 保存5个表格到不同的sheet
                basic_info.to_excel(writer, sheet_name='维修基本信息表', index=False)
                tools.to_excel(writer, sheet_name='维修所需工具表', index=False)
                materials.to_excel(writer, sheet_name='维修所需材料表', index=False)
                safety.to_excel(writer, sheet_name='维修安全措施表', index=False)
                steps.to_excel(writer, sheet_name='维修操作步骤表', index=False)

            # 返回状态、文件和所有表格数据
            return "Excel文件已生成，请点击下方链接下载", temp_file, basic_info, tools, materials, safety, steps
        except Exception as e:
            error_msg = f"保存Excel文件时出错: {str(e)}"
            # 返回错误消息和原始数据
            return error_msg, None, basic_info, tools, materials, safety, steps

    # 绑定事件
    submit_btn.click(
        fn=handle_submit,
        inputs=[user_input, chatbot],
        outputs=[chatbot, status, basic_info_table, tools_table, materials_table, safety_table, steps_table]
    )

    reset_btn.click(
        fn=handle_reset,
        outputs=[basic_info_table, tools_table, materials_table, safety_table, steps_table, status]
    )

    # 绑定保存按钮事件
    save_btn.click(
        fn=handle_save,
        inputs=[basic_info_table, tools_table, materials_table, safety_table, steps_table],
        outputs=[status, gr.File(label="下载Excel文件"), basic_info_table, tools_table, materials_table, safety_table, steps_table]
    )

    # 表格变化时更新状态
    def update_status(message):
        return message

    for table in [basic_info_table, tools_table, materials_table, safety_table, steps_table]:
        table.change(
            fn=update_status,
            inputs=[gr.Textbox(value="表格内容已更新")],
            outputs=status
        )

# 启动界面
if __name__ == "__main__":
    interface.launch()
