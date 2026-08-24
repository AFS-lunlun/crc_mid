# Streamlit 部署：Mid-Fusion 预后模型交互演示

面向论文 supplementary 的**预计算检索型**演示，不含实时推理。

## 本地运行

```bash
cd home/project/sci-web-streamlit
pip install -r requirements.txt
streamlit run app.py
```

## 更新 bundled 数据

```bash
python3 scripts/build_sci_web_streamlit_data_v2_b_1.py
```

生成 `cases.json`、`assets/` 预览图及内部溯源表（不随 Streamlit 部署包公开）。

## Streamlit Cloud 部署

1. 以本目录为 app 根目录，Main file = `app.py`
2. 部署前运行 build 脚本，提交 `cases.json` 与 `assets/`
3. Cloud 环境无法访问本地数据目录，**必须** bundled 预计算结果

## 功能说明

- 覆盖独立测试集全部病例，支持按 ID、TNM、浏览分类筛选
- 左侧：临床/剂量输入（只读）；右侧：预存预测、Case descriptor、Grad-CAM（如有）
- 不支持新病例上传或实时推理
- 测试集真实结局仅在「Retrospective reference」折叠区展示

## 文件结构

```
sci-web-streamlit/
├── app.py
├── cases.json
├── assets/
├── requirements.txt
├── .streamlit/config.toml
└── README.md
```
