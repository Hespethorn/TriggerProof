# TriggerProof

原来的失败用例现在被入口拦下了。它还测得到下游回执吗？

TriggerProof 是一个离线回归证据检查器。给它一份同步命令的四次运行记录和一份独立契约，它会分别报告原触发条件是否丧失、修复后门控是否符合预期，以及下游响应能否通过对照。适合在测试程序导出 JSON 后使用。无网络调用，无第三方依赖。

## 两分钟试用

使用 Python 3.10 或更高版本。在解压目录执行，Windows 可将 python3 换为 py -3。

```sh
python3 -m triggerproof check examples/constant.json
python3 -m triggerproof check examples/pass.json
```

第一条会返回退出码 1，这是示例要检出的缺陷。运行 `python3 -m triggerproof example masked` 可输出一份完整模板。

|示例|退出码|观察|
|---|---:|---|
|pass.json|0|门控阻止关闭状态的调用，启用后两类输入均正确映射|
|masked.json|1|门控通过，但失败输入仍被报告成成功|
|constant.json|1|失败输入映射正确，成功输入也被错误报告成失败|
|drift.json|2|启用配置改变了下游语义上下文，不能移用原结论|
|gap.json|2|原请求的阻断证据不完整|

## 接入自己的测试

复制 examples/pass.json 至本地私有目录，用独立契约填入 contract，再把四次实际运行的记录交给适配器导出。不要把真实轨迹提交到仓库。详见 [输入说明](docs/format.md)。

在 constant 示例中，原请求被拦截，因而 original_trigger 为 LOST。观察到的下游错误通过 contrast:WRONG_OUTPUT 指向对照运行。若只执行前两条修复后测试，恒定返回失败的错误实现也会被放过。

|结果|退出码|含义|
|---|---:|---|
|PASS|0|本次四条记录支持指定范围的验证结论|
|FAIL|1|发现违反门控或指定输出契约的证据|
|PENDING|2|证据不足、不可比或两组输出允许交叠|
|INVALID|3|文件或输入结构错误|

命令行用法错误由 argparse 返回 2。流水线应只对退出码 0 放行，并保留标准输出 JSON。检查器依赖输入真实性和契约正确性，不采集事件、不证明因果关系、不自动生成测试，也不执行设备操作。仅支持一次请求对应一个必需同步响应的简化场景。发现某项前提不满足时可能提前返回，报告不保证列出所有问题。

## 源码构建

```sh
python3 -m unittest discover -s tests -v
python3 build.py
python3 dist/triggerproof-0.1.0.pyz --version
```

## 后续发展

|版本计划|目标|验收条件|
|---|---|---|
|0.2|从独立记录的入口、依赖和响应事件生成四次运行摘要|乱序、错请求和缺失事件不能变成通过|
|0.3|增加批量检查与 JUnit XML 报告|保留每个用例的证据不足状态和原始失败位置|
|0.4|支持会话代次和异步确认窗口|迟到旧会话确认不能支持本次成功声明|
|1.0|稳定输入格式、迁移指南与多平台验证|兼容样例库和跨版本回归检查通过|

目前仅 0.1.0 已实现。路线图会按实际接入反馈调整。

## License

[MIT](LICENSE)
