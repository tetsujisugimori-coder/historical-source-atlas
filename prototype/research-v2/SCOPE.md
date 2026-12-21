# 横断閲覧 第2次研究試作

- Work Cloud / 八兵衛の実装担当 / Git・Python・Node・Playwright。正式CIの起動は含めない。
- 基点 main e5cc5d0b833ecb6b0cc0136bf7ca30513e5bc524。既存の横断閲覧第1次 6bcbc13a3c39547eba5504f65d16907e3923c018（配布ZIP SHA-256 20782499bde0ed56d358c15088cdbc79d8c8ab969ff2696ab6c587c26958d053）の研究ページを再利用した（当時の243件・巻第十未公開という旧版の証拠はそのまま保持）。今回の互換候補は main c538a505 の公開249件として巻第十6件を加える。
- 既存Pages生成・作品データへの変更なし。試作は prototype/research-v2 の単独追加。SQLiteは生成・変更しない。
- 受入条件：対象249 ID、旧ビューアのバイト維持、絞り込み・直接参照・戻る・比較URL、誤条件・逆範囲・不正比較IDを含む正負対照、日付の精度表示、人物比定未確認、PC/携帯幅。Windows/iPhoneの物理受入は別判定。
- 城郭・外交を語で拾う機能は候補抽出であり、本文全文や構造化された城郭台帳の検索ではない。年・季節・範囲は既存候補を継承、収録順の例は歴史上の順序の断定ではない。
- 比較の最大2件は閲覧者の選択。記事の同一性を判定しない。政事・教訓・信仰等は既存の手動タグと記述の立場を表示し、記事全件を分類したとは扱わない。
- 試験票は端末報告の記録補助。自動判定、第三者署名、正式保存受領票ではない。同梱サーバーを使用。
- 再開：クリーンな固定checkoutから python prototype/research-v2/build_preview.py NEW_OUTPUT_DIR を実行。その後 python prototype/research-v2/acceptance.py NEW_OUTPUT_DIR EVIDENCE_DIR。WPEは利用可能なPlaywright対応版の起動経路を ATLAS_WEBKIT に指定。
