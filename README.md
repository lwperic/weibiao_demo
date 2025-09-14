# 维修标准信息生成器

## 项目简介

维修标准信息生成器是一个基于Gradio和DeepSeek API的智能工具，用于自动生成维修标准信息。该工具可以根据用户输入的维修需求，自动生成包含维修基本信息、所需工具、所需材料、安全措施和操作步骤的标准化维修信息。

## 功能特点

- **智能生成**：利用DeepSeek AI模型自动生成详细的维修标准信息
- **可视化编辑**：提供表格界面，方便用户查看和编辑维标信息
- **多格式输出**：支持HTML界面展示和Excel文件导出
- **用户友好**：直观的界面设计，操作简单
- **结构化数据**：生成的维标信息包含5个标准化表格，确保信息的完整性

## 安装步骤

1. 克隆或下载本项目到本地
2. 安装必要的依赖项：

```bash
pip install -r requirements.txt
```

3. 配置API密钥：
   - 在项目根目录创建或修改.env文件（如果尚未创建），并添加您的DeepSeek API密钥：
   ```
   DEEPSEEK_API_KEY=your-api-key-here
   ```
   - 确保.env文件位于项目根目录下，程序启动时会自动加载该文件中的配置

## 使用方法

1. 运行程序：

```bash
python weibiao_interface.py
```

2. 在浏览器中打开显示的URL（通常为 http://localhost:7860）

3. 在右侧"AI助手对话区"的输入框中输入您的维修需求，例如：
   - "生成高压开关柜机械故障的维修标准"
   - "生成电机转子更换的维修标准"

4. 点击"生成维标信息"按钮，等待AI生成维修标准信息

5. 生成的维标信息将显示在左侧工作区的5个表格中，您可以进行编辑

6. 完成编辑后，点击"保存为Excel"按钮导出维标信息

## 项目结构

```
weibiao_demo/
├── weibiao_interface.py  # 主程序文件
├── weibiao_1757841278.xlsx  # 示例Excel文件
├── .env  # 环境变量配置文件（包含API密钥）
└── requirements.txt  # 项目依赖
```

## 核心表格说明

生成的维修标准信息包含以下5个表格：

1. **维修基本信息表**
   - 维修项目名称
   - 设备类型
   - 故障类型
   - 维修等级
   - 动火等级
   - 维修工期

2. **维修所需工具表**
   - 序号
   - 工具名称
   - 工具规格
   - 工具数量

3. **维修所需材料表**
   - 序号
   - 材料名称
   - 材料规格
   - 材料数量

4. **维修安全措施表**
   - 序号
   - 安全措施名称

5. **维修操作步骤表**
   - 序号
   - 操作步骤
   - 技术要点
   - 注意事项
   - 安全事项
   - 操作时长
   - 备注

## 技术栈

- **Gradio**：用于构建用户界面
- **Pandas**：用于数据处理和表格操作
- **OpenAI**：用于与DeepSeek API交互
- **LangChain**：用于与AI模型集成

## 注意事项

1. 确保您的DeepSeek API密钥有效且具有足够的配额
2. 生成的维标信息可能需要根据实际情况进行调整
3. 请妥善保管您的API密钥，不要在公开场合分享
4. .env文件中包含的API密钥示例值"your-api-key-here"需要替换为您自己的实际API密钥
5. 不要将.env文件提交到版本控制系统或分享给他人

## 常见问题

**Q: 为什么无法生成维标信息？**
A: 请检查您的网络连接和API密钥是否有效。确保.env文件中的DEEPSEEK_API_KEY值已正确设置。

**Q: 如何修改生成的维标信息？**
A: 在左侧工作区的表格中直接编辑内容即可。

## 贡献指南

欢迎提交问题和改进建议！

## 许可证

本项目仅供学习和研究使用。

如果您觉得这项工作有帮助，请考虑引用：

```bibtex
@misc{weibiao-demo-2025,
  title={weibiao-demo: A simple demonstration system for generating and editing maintenance standards using LLM},
  author={Lei wen ping},
  year={2025},
  publisher = {GitHub},
  journal = {GitHub repository},
  howpublished = {\url{https://github.com/Leiwenping/weibiao-demo}},
}
```