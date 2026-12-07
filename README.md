# Historical Source Atlas（史料基点の資料）

歴史史料の**記事を一件ずつ**収集・整理し、年表や地図などの表示へつなげるオープンな試作プロジェクトです。最初の題材は『永享記』です。

## データ管理の原則

1. 一年に複数の記事があれば、それぞれ独立したレコードとして登録します。
2. 同じ事件が複数の史料に記されていても、記事を統合しません。相互の関係は別テーブルで管理します。
3. 本文・出典・原文の日付と、現代語の要約・研究上の推定を区別します。
4. 史料に記された和暦、先発グレゴリオ暦への換算年月日（または期間）、研究上の推定日付を別項目で保持します。換算根拠・確認状況を残します。
5. 根拠が不足する地理的位置・日付・史実認定は確定値として扱いません。

## 最初の試作：『永享記』v0.12

- [試作の説明と出典](prototype/eikyouki/README.md)
- [閲覧用HTML年表](prototype/eikyouki/index.html)
- [記事データ（JSON）](prototype/eikyouki/eikyouki_records.json)
- [データベース構造（SQL）](prototype/eikyouki/schema.sql)

Python 3 の標準ライブラリのみで SQLite データベースを生成し、整合性を確認できます。

```sh
python prototype/eikyouki/build.py
python prototype/eikyouki/test_dates.py
```

**ご注意：** 現在の192件は史料記事の「仮登録候補」です。Wikisource固定版（oldid=218476）の最終物語章まで採録しましたが、初期記事には原文未収録のものがあり、底本画像・異本・伝本所属との全文対照および史実認定は未了です。暦換算も一部暫定・未照合です。展示・研究で確定した史実として再利用しないでください。

## 開発状況

このリポジトリは初期試作です。公開リポジトリですが、公開は内容の学術的検証を意味しません。地図連携・記事増補・出典検証・校訂管理は今後の検討対象です。

## 参考資料

- [Wikisource『永享記』](https://ja.wikisource.org/wiki/永享記)
- [国立天文台 暦計算室・暦日データベース](https://eco.mtk.nao.ac.jp/cgi-bin/koyomi/caldb.cgi)

※史料の転載・再利用に際しては各原典・掲載元の権利表示および利用条件を個別に確認してください。本リポジトリに外部史料本文の自由な二次利用を一括して許諾するものではありません。

## 第7便

「持氏満貞御最期の事」6記事（EK-0041〜0046）を追加。既存40記事・1,440値は不変。日付のない4記事はNULL。詳細は[第7便採録台帳](docs/eikyouki-intake-batch07.md)。学術的検証とソフトウェア受入は別判定。


## 第8便
「憲実出家之事」5記事 EK-0047〜0051を追加し計51記事。既存46記事1656項目は不変。史料内の動機と史実認定を分離。詳細は [第8便台帳](docs/eikyouki-intake-batch08.md)。

## 第9便
「結城籠城事」17記事 EK-0052〜0068と「村岡合戦事」14記事 EK-0069〜0082を追加（計82）。旧51記事1836項目は型とNULLを含め保全。第9便原文と校訂注を収録し、鎌倉大草紙補文を明示。詳細は [台帳](docs/eikyouki-intake-batch09.md)。PR #27 は2026-11-10確認時点でマージ済み（main f823640）。本番Pages反映の確認は別工程。公開URLは https://tetsujisugimori-coder.github.io/historical-source-atlas/ 。

## 第10便
「結城落城の事」20記事 EK-0083〜0102を追加（全102）。既存82記事2952値を保全。物語本文と独立校訂注・頁標識を分離表示。6記事はNAOJ照合の暫定換算、14記事は日付不明。詳細は[第10便台帳](docs/eikyouki-intake-batch10.md)。第10便PR #29はマージ済み（main c0dfa1cf）。本番反映の確認は別工程。

## 第11便
「成氏の御事」15記事 EK-0103〜0117、総117記事。怪異譚0106と討殺場面0107を独立登録し、双方の注記に叙述上のつながりを記録。2暫定換算・13日付不明。第10便PR #29はマージ済み（main c0dfa1cf）。[第11便台帳](docs/eikyouki-intake-batch11.md)参照。第11便PR #31はmain ff4d4ecへマージ済み。本番公開の確認は別工程。

## 第12便
「堀越御所御下向之事」12記事（EK-0118〜0129）を追加し全129記事。御教書は1文書の内部5条項として検索・固定参照可能。既存117記事4,212値を保全。寛正2年10月は日不明の月範囲のみ暫定換算し、原文〈幸巳〉は未訂正。底本・異本・実発給・史実認定は未検証。詳細は [第12便台帳](docs/eikyouki-intake-batch12.md)。第11便PR #31はmain ff4d4ecへマージ済み。第12便はDraft提出対象で、マージ・Pages公開は別判断。

## 第13便

「京都軍之事」2記事EK-0130〜0131を追加し全131記事。開始日と一続きの伝聞を分離し、後者の日付はNULL。旧129記事4,644値を保全。応仁元年5月26日は先発グレゴリオ1467-07-06へ暫定換算。史実・底本・異本・校訂は未検証。[第13便採録台帳](docs/eikyouki-intake-batch13.md)を参照。

## 第14便

「古河城の事」7記事EK-0132〜0138を追加し全138記事。第13便までの131記事4,716値と既存補助データを保全。落城、武士への評言、文明9年の帰還、関宿・古河城の説明、和睦と八家、旧館由緒、龍崎の祭祀伝承を分離。文明3年・9年の和暦は原文から採録するが、独立暦照合が未了のため換算日付はNULL。学術認定は未検証。[第14便採録台帳](docs/eikyouki-intake-batch14.md)を参照。Draft PR #39はマージ・製品受入を別途判断。

## 第16便

「太田最後之事」8記事（EK-0160〜0167）を仮登録し、[第15便](docs/eikyouki-intake-batch15.md)までの159記事を加えて全167記事。文明18年（1486）の対応年を1記事に登録し、現代暦への換算値は未登録。前章末の終記と後続本文に関する校合注を踏まえ、後続章の所属は未確認として扱う。[第16便採録台帳](docs/eikyouki-intake-batch16.md)を参照。

## 第17〜19便：Wikisource固定翻刻の最終物語章まで

第17便「山内扇谷不和之事」8記事（EK-0168〜0175）、第18便「高見原合戦之事」8記事（EK-0176〜0183）、第19便「早雲蜂記之事」9記事（EK-0184〜0192）を追加し、**合計192記事**を仮登録。第19便は[PR #49](https://github.com/tetsujisugimori-coder/historical-source-atlas/pull/49)でmainに統合済みです。固定翻刻の最終物語章まで採録した状態であり、底本・異本・伝本所属や史実の検証完了を意味しません。詳細は[第17便](docs/eikyouki-intake-batch17.md)・[第18便](docs/eikyouki-intake-batch18.md)・[第19便](docs/eikyouki-intake-batch19.md)の各台帳と、[底本画像対照の準備](docs/eikyouki-post-intake-preflight.md)を参照。

## 第二作品『北条五代記』

巻第一の5節（HG-0001〜0005）と巻第二の7節（HG-0006〜0012）、巻第三の7節（HG-0013〜0019）、巻第四の4節（HG-0020〜0023）、巻第五の8節（HG-0024〜0031）、巻第六の5節（HG-0032〜0036）、巻第七の5節（HG-0037〜0041）、巻第八の6節（HG-0042〜0047）、巻第九の4節（HG-0048〜0051）を仮登録しました。巻第一では人物 `P-ISE-SHINKURO-0001` から『永享記』の関連記述へ暫定的にリンクできます。巻第一〜第九の本文全文は未収録で、底本画像は巻第一の指定表記2箇所を照合済みです。

巻第十の6節（HG-0052〜0057）は固定翻刻本文も収録。[第10便採録台帳](docs/hojo-godaiki-intake-batch10.md)。底本校合・史実確定とは区別します。

- [10巻57記事の簡易閲覧（両作品計249記事）](prototype/hojo-godaiki/index.html)
- [採録データ・検証手順](prototype/hojo-godaiki/README.md)
- [公開サイトの作品目次](https://tetsujisugimori-coder.github.io/historical-source-atlas/works/)は[作品目録](prototype/works.json)から生成します。新しい作品は閲覧用HTMLを作成し、作品目録の `viewer_path` と `published_slug` に登録すると目次に加わります。
- 採録台帳 [第1便](docs/hojo-godaiki-intake-batch01.md)・[第2便](docs/hojo-godaiki-intake-batch02.md)・[第3便](docs/hojo-godaiki-intake-batch03.md)・[第4便](docs/hojo-godaiki-intake-batch04.md)・[第5便](docs/hojo-godaiki-intake-batch05.md)・[第6便](docs/hojo-godaiki-intake-batch06.md)・[第7便](docs/hojo-godaiki-intake-batch07.md)・[第8便](docs/hojo-godaiki-intake-batch08.md)・[第9便](docs/hojo-godaiki-intake-batch09.md)
