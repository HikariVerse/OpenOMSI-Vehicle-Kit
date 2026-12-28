# 参与开发 · Contributing

欢迎从能复现的最小问题开始。给出引擎和工具版本、输入的单位与坐标、观察机位、预期和实际，附一个不会泄露私有模型的最小部件。用 `F` 编号关联已知问题。纯文档更正可直接指向章节与依据。

1. 提交一个主题。修改某个算法时，说明输入契约、退化情形、旧行为和预计影响。记录运行过什么、哪些尚未运行。不要把历史运行结果当作本次结果。
2. 只提交有权贡献的材料。原创代码按 MIT，原创文档、技术图和教学资产按 CC BY 4.0。展示图另议。不要附带整车、私人装配表、第三方车包、游戏文件、个人路径、账号、原始日志或授权不明的字体与声音。
3. 手册维护用 Python-Markdown 3.8 运行 `python -B -X utf8 site/build.py`。保留已有证据的原始含义，修改来源记录注明原因。更新 `manifest.json` 时按仓库相对路径、文件字节数和 SHA-256 排序，排除 Git 元数据、字节码缓存和清单自身。未执行的检查请明确写出。
4. 遇到隐私或密钥泄露，请优先通过 GitHub 私密漏洞报告渠道（如已开放）联系维护者，不在公开 issue 重贴内容。

Please submit one focused change. Include units, engine version, a minimal original fixture, expected versus observed behaviour and the checks actually performed. Keep absent tests visible. Respect [component licensing](LICENSING.md), use only material you may contribute under the corresponding terms, and exclude private layouts, complete models, engine files, credentials and identifiable logs. Keep generated indices in sync with editorial changes.
