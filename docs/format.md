# JSON 输入格式 v1

文件为 UTF-8 JSON 对象，schema 为整数 1。以 examples/pass.json 为完整参考。字段区分大小写，未知扩展字段不参与判定。

## 契约 contract

operation、stage、context 分别为逻辑操作、处理阶段和经过独立确认的语义上下文。trigger 和 control 是两个不同的输入类别。allowed 将这两个类别各自映射至非空字符串列表。集合有交集时，某个恒定声明可能对两者都合法，不能判定配对通过。已确认的单侧违规仍可报告。

## 运行记录

|键|门控与依赖|观察目标|
|---|---|---|
|before|旧版本关闭配置仍放行|必须观测到原失败触发和违规输出|
|blocked|新版本关闭配置应拒绝|门控拒绝，依赖未调用，完整窗口内无回执|
|rebuild|新版本合法启用|在同一语义下重建原依赖输入|
|contrast|新版本合法启用|改变指定输入类别，保持相同目标实现|

- run 为互异运行编号。request 为本次请求号，reply 为实际响应关联的请求号。单次运行限一个请求。跨运行不要求编号相同。
- build 是构建标识，后三次相同且与旧版不同。implementation 是配置选择的目标处理实现标识，后三次应相同，阻断时仍记录配置的目标。
- operation、stage 与契约一致。context 由适配器根据代码依赖或独立观测填写。必须考虑启用位是否也改变下游处理分支。若不能证明语义相容，填写 null。检查器只比较标签。
- enabled、reached、complete 是布尔值，依次表示配置启用、实际到达下游边界、独立观测完整。gate 为 allow 或 deny，须来自实际门控记录。缺失证据不要伪造成拒绝，使用 complete=false，无法填写必要字段时拒绝导入。
- origin 在依赖侧观测时为 dependency。fact 为独立观测的依赖输入类别。output 为解码的实际回执类别。不可由回执反推 fact。
- 未调用时 origin、fact、reply、output 四项均为 null。已到达且窗口完整，却无必需响应时 reply 和 output 均为 null，记为失败。关联错误单独记为证据不足。

所有标签为非空字符串，允许 null 的字段仅有 context、origin、fact、reply、output。JSON 内的来源标记不是对来源真实性的认证。
