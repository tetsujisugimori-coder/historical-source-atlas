# 第4次・固定版対応の実機試験票

## 配布手順
1. 研究版ソースを固定した後、`test-sheet.html`・`test-sheet.js`・`test-sheet-validation.js` を `site/research/` にコピーする。
2. `python stamp-test-sheet.py site/research/test-sheet.html HEAD TREE` を実行する。両方とも固定GitオブジェクトIDの40桁。Gitの追跡対象HTML自体にHEADを書き戻さない。
3. 通常の配布マニフェストをステージ済みファイルから作成し、ZIPを確定する。
4. `python make-test-receipt.py Atlas-Review.zip`。ZIPの外に `Atlas-Review.zip.test-receipt.json` が生成される。受領票をZIPの中へ戻さない。
5. 配布者はZIPと受領票をセットで提供する。利用者は展開前にSHA-256を照合する（PowerShell: `Get-FileHash .\Atlas-Review.zip -Algorithm SHA256`）。試験票自身はユーザーが選んだ受領票の **対象版** を照合し、ZIP本体のSHAは再計算しない。受領票は運用上の参照票であり、電子署名・長期保全票ではない。

## 記録・復元
- HTTPSまたは同一家庭内LANの専用URLで研究版を開く。外部受領票のJSONを選ぶ。担当者名には個人名ではなく略号を推奨。
- 日時、担当、端末、OS、ブラウザーと版、向き、試験条件を記入。個別試験は NOT_RUN / PASS / FAIL / BLOCKED。
- JSONを手元に保存する。iPhoneは「ファイルに保存」または控えのコピーを利用。この試験票は手動記録で、アップロードなどの外部送信は行わない。
- 再起動後は同じアドレス・端末・ブラウザーで、同じ受領票を選択してから「保存済みを読み戻す」。別のアドレス（LAN/loopbackの切替を含む）や別端末では、手動で同じ配布版の控えを読み込む。
- 別HEAD/tree/版/ZIPの判定は取り込まない。旧版の観察だけは別の読み取り専用欄で確認でき、既存フォームと保存済み記録は変更されない。手元への控えの保存・復元で正式受入を証明しない。
- 表示幅390pxのブラウザー自動試験はiPhone実機ではない。端末の向き・拡大・終了再起動は端末ごとに検証する。

## 検査
`node --test test-sheet.test.cjs` で正対照、別版・別ZIP、重複キー（エスケープを含む）、未知スキーマ、不正日時、未記入条件、旧版を検査。 `test-sheet-browser.py` は架空の固定版を生成した独立localhost配布例で、固定版メタデータの表示、外部受領票、送受信、同版の復元、別配布版・重複キー拒否を通す。`ATLAS_CHROMIUM` と `ATLAS_WEBKIT` でPlaywright互換の実行バイナリーを指定。正式CI・実機・長期保全・署名確認とは別。
