# ProofPath 工作流程（W1 人工走通版）

flowchart TD
    A[粘贴 JD] --> B{提取并确认要求}
    B -->|通过| C[选任务 + rubric 亮牌]
    B -->|要求不明确| A
    C --> D[提交版本 V1/V2/V3]
    D --> E{双评估}
    E -->|通过| F[证据卡]
    E -->|评估不通过| D
    F --> G[版本对比归档]
