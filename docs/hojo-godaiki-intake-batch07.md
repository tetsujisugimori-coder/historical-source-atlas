# 北条五代記 第7便　巻第七

- 作業 Issue [#71](https://github.com/tetsujisugimori-coder/historical-source-atlas/issues/71)。基準 main `d047eebc43d1ae87688c8f406bbcb3e574866f2d`、tree `65d5283ef0ecdda1d0f87b844996bbccbf51d897`。
- [総目録の固定版217783](https://ja.wikisource.org/wiki/Special:PermanentLink/217783)と[巻第七の固定翻刻214091](https://ja.wikisource.org/w/index.php?oldid=214091&title=北条五代記/巻第七)で、巻頭目次と本文の5見出し・アンカー・掲載順が一致した。第4節の「付人魚の事」は同じ節に収め、第5節の結語後の巻末標記は記事に含めない。固定版の画面表示は2023年11月20日00:36。
- 翻刻の底本は博文館編輯局1899年刊、[国立国会図書館 PID 1882605](https://dl.ndl.go.jp/pid/1882605)所収。巻頭と本文のコマ参照528〜539が[公式IIIFマニフェスト](https://dl.ndl.go.jp/api/iiif/1882605/manifest.json)にあることを確認した。
- 1節1記事で仮登録し、『北条五代記』41記事、『永享記』192記事、計233記事。現行版の原節リンクと採録時の固定版リンクを表示する。本文全文の収録、底本画像との本文照合、異本校合、暦換算、人物・事件の同定と史実認定は保留。

## 節境界と年代

日付は翻刻中の個別の叙述に対応し、表示文言をJSONとSQLiteの `original_date` に収録する。節全体の代表年月日は未付与。以下の年月日や年号表記は翻刻の読みを示す。

| ID | 固定版の節 | 叙述と年代表記の範囲 |
| --- | --- | --- |
| HG-0037 | [伊勢新九郎伊豆相摸を治る事](https://ja.wikisource.org/w/index.php?oldid=214091&title=北条五代記/巻第七#七-一) | 冒頭の天正十八年七月六日は氏直の代の滅亡。黄瀬川を越える伝承と、延徳年中に清水浦から渡海する老士の異説を併載する。後者には病人の救済と深根での殺害の両方があり、語り手が仁義を論じる。治承四年八月十七日は引用された頼朝挙兵、明応頃は本文の小田原奪取説、永正十五年七月十一日は新井の城の落城、天文十五丙午年は氏康と憲政の大合戦に付く。 |
| HG-0038 | [駿河海にて船軍の事](https://ja.wikisource.org/w/index.php?oldid=214091&title=北条五代記/巻第七#七-二) | 天正八年春は勝頼の駿河出陣、そこに続く三月十五日は未明に勝頼方の船が重須へ来た場面。貞観十七年冬は後段で引く富士の伝承。勝負の評価は老士の発言として読む。 |
| HG-0039 | [上杉三郎景虎滅亡の事](https://ja.wikisource.org/w/index.php?oldid=214091&title=北条五代記/巻第七#七-三) | 永禄十二年春は三郎の越後入り、元亀元年十月三日は本文が記す氏康の死、天正六年三月十三日は輝虎の死と、同日と記す景勝の本城入り。景虎の死は本文が勝頼側に帰す叙述で、独立した年月日は記されない。輝虎の遺言は別の語りに現れ、老士も仮定として評する。 |
| HG-0040 | [東海にて魚貝取尽す事付人魚の事](https://ja.wikisource.org/w/index.php?oldid=214091&title=北条五代記/巻第七#七-四) | 魚介の減少については語り手から見た「二十四五年以来」。天文六年夏は氏綱と鰹、同年七月上旬は朝定出陣の報、同月十五日は夜戦。文治五年夏・建保元年夏・建仁三年四月・宝治元年三月十一日・同二年秋は人魚漂着の伝承に付く。建仁三年四月は津軽の浦での漂着に付く表記で、続いて言及される実朝の死の年月日は本文に明記されない。 |
| HG-0041 | [兵法勝負の事](https://ja.wikisource.org/w/index.php?oldid=214091&title=北条五代記/巻第七#七-五) | 天正の頃は諸岡一羽をめぐる話の導入。文緑二年癸巳九月吉日は土子泥之助の願書、文録二年癸巳九月十五日は岩間小熊の札に付く。本文の年号表記の違いを保持した。勝負の日は別に記されず、語り手が見きれなかったことと奉行側の証言を分けて扱う。 |

## 比較候補

| 巻第七 | 比較先 | 根拠と留保 |
| --- | --- | --- |
| HG-0037 | 巻第一 [HG-0001](https://tetsujisugimori-coder.github.io/historical-source-atlas/hojo-godaiki/#HG-0001)・[HG-0002](https://tetsujisugimori-coder.github.io/historical-source-atlas/hojo-godaiki/#HG-0002) | 新九郎の表記・出自、駿河から伊豆への進出と、両上杉の争いから小田原進出に至る叙述を対照する。 |
| HG-0037 | 巻第二 [HG-0008](https://tetsujisugimori-coder.github.io/historical-source-atlas/hojo-godaiki/#HG-0008)、巻第三 [HG-0018](https://tetsujisugimori-coder.github.io/historical-source-atlas/hojo-godaiki/#HG-0018)・[HG-0019](https://tetsujisugimori-coder.github.io/historical-source-atlas/hojo-godaiki/#HG-0019) | 両上杉の不和、早雲の夢と進出の叙述を比較する。巻第三の年代を追う記述での延徳年中と、巻第七で同年代を付す老士の渡海説では、年代がどの行動を示すかに注意する。 |
| HG-0037 | 巻第四 [HG-0022](https://tetsujisugimori-coder.github.io/historical-source-atlas/hojo-godaiki/#HG-0022) | 巻第四は駿河での年貢免除と百姓の協力、巻第七の異説は西伊豆での病人救済と住民の帰順を語る。早雲と住民の関係の描き方を比較する。 |
| HG-0037 | 『永享記』[EK-0121](https://tetsujisugimori-coder.github.io/historical-source-atlas/?ref=EK-0121#EK-0121)・[EK-0184](https://tetsujisugimori-coder.github.io/historical-source-atlas/?ref=EK-0184#EK-0184)・[EK-0187](https://tetsujisugimori-coder.github.io/historical-source-atlas/?ref=EK-0187#EK-0187)〜[EK-0192](https://tetsujisugimori-coder.github.io/historical-source-atlas/?ref=EK-0192#EK-0192) | 茶々丸の呼称、新九郎の出自や氏名、今川氏親と高国寺、堀越御所の内紛、関戸の最期を対照する。巻第七の「関戸幡摩守吉信」と『永享記』の「関戸播磨守」、渡海異説と『永享記』の今川への援軍要請をそれぞれの記述として比較する。 |
| HG-0038 | 巻第三 [HG-0015](https://tetsujisugimori-coder.github.io/historical-source-atlas/hojo-godaiki/#HG-0015)、巻第五 [HG-0030](https://tetsujisugimori-coder.github.io/historical-source-atlas/hojo-godaiki/#HG-0030)、巻第六 [HG-0032](https://tetsujisugimori-coder.github.io/historical-source-atlas/hojo-godaiki/#HG-0032) | 鉄炮の普及と船軍での運用、天正七年秋と同八年春の浮島が原・三島をめぐる対陣、長久保・高国寺など駿河の諸城の扱いを、異なる場面や時点で比較する。 |
| HG-0039 | 巻第六 [HG-0036](https://tetsujisugimori-coder.github.io/historical-source-atlas/hojo-godaiki/#HG-0036) | 景虎の滅亡をめぐる景勝・勝頼の描写を比較する。巻第七は贈金、家老の進言、輝虎の遺言をめぐる別の語りを加える。責任や経緯の史実認定は保留。 |
| HG-0040 | 巻第二 [HG-0006](https://tetsujisugimori-coder.github.io/historical-source-atlas/hojo-godaiki/#HG-0006) | 両節は天文六年七月十五日の氏綱・朝定の戦いを語る。巻第二は河越攻めの経緯、巻第七は鰹を吉兆とする逸話と夜戦を中心に据える。 |
| HG-0041 | 巻第四 [HG-0021](https://tetsujisugimori-coder.github.io/historical-source-atlas/hojo-godaiki/#HG-0021) | 鹿島明神と兵法の結び付け方を比較する。巻第四は兵法の始まりを鹿島大明神に結び付け、飯篠山城守家直の伝承を記す。巻第七は弟子の願書と師への恩を語る。 |

比較先は候補として記録し、人物台帳や記事間の確定リンクには反映しない。

## 検証と作業環境

- 固定翻刻・総目録の取得と照合、採録、JSON・SQLite・HTML検証、PagesステージングはWork Cloud（Linux）で実施。正式CIはGitHub Actionsで実施する。
- 既存228記事と人物台帳の維持を検査する。巻第七の固定版取り違え、固定版欠落、3形式への同時誤記、節アンカー取り違えを故障注入で確認する。CIでは作品目次から巻第七への導線と、Chromiumで全41節のWikisourceリンクを検査する。
