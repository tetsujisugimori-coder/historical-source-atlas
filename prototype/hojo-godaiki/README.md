# 北条五代記 巻第一〜巻第十

- `hojo_godaiki_records.json` に巻第一5節（HG-0001〜0005）と巻第二7節（HG-0006〜0012）、巻第三7節（HG-0013〜0019）、巻第四4節（HG-0020〜0023）、巻第五8節（HG-0024〜0031）、巻第六5節（HG-0032〜0036）、巻第七5節（HG-0037〜0041）、巻第八6節（HG-0042〜0047）、巻第九4節（HG-0048〜0051）の見出し・要約・閲覧リンクを収録。巻第一の固定版情報は既存の `metadata`、巻第二から巻第九は `metadata.additional_volumes` に保存。本文欄はNULL。
- `person_links.json` に巻第一と『永享記』の暫定人物対応、史料ごとの表記、根拠URLを保存。底本画像を照合した範囲は巻第一の指定表記2箇所。
- `index.html` で各巻の節と固定版参照を閲覧可能。
- `build.py` で両作品249記事の独立SQLiteを生成。記事単位の閲覧URLは `article_source_urls.source_url`、北条五代記57記事の固定版URLは `article_fixed_sources.fixed_source_url` に保存。いずれも `article_id` で参照する。`editions.base_url` は刊本版の既存の参照値で、北条五代記各記事の固定版は `article_fixed_sources` から取得する。人物言及8件の根拠URLは `person_mentions.evidence_url` に保存。
- `test_batch01.py` で10巻のJSON・HTML・SQLiteと出典対応を検査。節リンク専用CIではChromiumで全57節を実際に開く。

```sh
python prototype/hojo-godaiki/test_batch01.py
python prototype/hojo-godaiki/build.py
node --test prototype/hojo-godaiki/verify_source_navigation.test.cjs
```

採録の基準は[巻第一の固定版217784](https://ja.wikisource.org/w/index.php?oldid=217784&title=北条五代記/巻第一)、[巻第二の固定版214082](https://ja.wikisource.org/w/index.php?oldid=214082&title=北条五代記/巻第二)、[巻第三の固定版214086](https://ja.wikisource.org/w/index.php?oldid=214086&title=北条五代記/巻第三)、[巻第四の固定版214581](https://ja.wikisource.org/w/index.php?oldid=214581&title=北条五代記/巻第四)、[巻第五の固定版214088](https://ja.wikisource.org/w/index.php?oldid=214088&title=北条五代記/巻第五)、[巻第六の固定版214090](https://ja.wikisource.org/w/index.php?oldid=214090&title=北条五代記/巻第六)、[巻第七の固定版214091](https://ja.wikisource.org/w/index.php?oldid=214091&title=北条五代記/巻第七)、[巻第八の固定版214096](https://ja.wikisource.org/w/index.php?oldid=214096&title=北条五代記/巻第八)、[巻第九の固定版214097](https://ja.wikisource.org/w/index.php?oldid=214097&title=北条五代記/巻第九)。記事の閲覧リンクはWikisource現行ページの該当節を開く。各巻の全文、暦換算、異本、史実認定の照合状態は各採録台帳に記録する。

巻第六〜巻第九の公開カードとJSON・SQLiteには、個別の出来事に対応する年代表記を記録しています。節を代表する正規化年月日は未付与です。

巻第十6節（HG-0052〜0057）の固定翻刻本文は[採録台帳](../../docs/hojo-godaiki-intake-batch10.md)を参照。巻第一〜第九の本文欄には変更なし。
