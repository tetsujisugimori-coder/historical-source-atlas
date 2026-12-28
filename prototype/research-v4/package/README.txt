Historical Source Atlas · 横断閲覧 第4次研究試作（正式公開版ではありません）

Windows：別フォルダーに展開し、Python 3（py ランチャー付き）で START-ATLAS.cmd を開く。127.0.0.1 のローカル表示。
iPhone：PCとiPhoneを同じ、信頼できる家庭内Wi-Fiに接続。Windowsで「ipconfig」を実行し、使用中のネットワークアダプターの「IPv4 アドレス」を確認。
START-ATLAS-IPHONE.cmd を開き、上記アドレスを入力。表示されたURLをSafariへ入力する。
HTTPは暗号化されない。短時間の確認専用。公衆Wi-Fiで使わず、授受用URLは共有しない。
このパッケージは公開済み記事と研究候補のみ。ルーター、ポート転送、組織・Windowsのセキュリティ設定を変更しないでください。
止めるには黒い起動ウィンドウで Ctrl+C。つながらない場合はPCとiPhoneの同じネットワーク接続とPCのIPv4を再確認。
Windowsの物理操作／iPhone Safari実機は今回の自動試験に含まれません。
集計と試験：画面中の「実機試験票」。T01以降の試験項目。Ctrl+C前に「控えを表示」の内容を必要に応じてコピー。
「このブラウザーへ保存」は同じオリジン内の一時的手段。URLやポートが変わる場合はエクスポートを優先。
記事の正本は従来の閲覧ページ。暫定の人物対応と分類は、同一人物・同一事件・確定年代を示さない。
固定HEAD/tree、収録ファイルのサイズ・SHA-256は manifest.json。ZIP自体のサイズ・SHA-256は配布時の照合票。

正式公開とは独立した隔離研究版。Windowsでは Python 3.10+（py -3 ランチャー必須）、iPhoneは家庭内LANのプライベートIPv4を明示。携帯幅確認はiPhone Safari実機の結果ではありません。

固定版の試験を記録：
配布ZIPと一緒に届いた「.zip.test-receipt.json」を端末にも保存します。
試験票でまず受領票を選び、表示したHEAD/treeとZIP SHAを確認してください。
再起動したら同じ受領票を選択し、「保存済みを読戻し」。旧版のPASSは引き継ぎません。
受領票のSHAはZIP外部にあります。PCで確認するには PowerShell の Get-FileHash -Algorithm SHA256 を利用してください。
