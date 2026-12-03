# エボラ・ダッシュボード
2026-12-03整理版。GitHub Pages向け静的サイト。日本語・英語。

## 入れ替え
GitHub Desktop で mosuzuki/drc_mobility を開き、最新の main を取得。既存フォルダはバックアップし、.git だけを残して中身を入れ替える。本ZIPの drc_mobility-main フォルダ内の内容を直下へコピー（.github、.gitignore を含む）。Commit / Push は一回で行う。リポジトリ名・URL・履歴は維持される。

## データ
- public_report_summary.csv：全国の報告値（N201、2026-12-01、公開12-02まで）。N181–N201は添付PDFの全国集計を照合。
- public_country_totals.csv：WHO・NCDCの国別報告値。基準日と出典付き。
- その他の data/ は旧グラフの表示に必要な既存入力（N180以前）。予測を再計算せず、260日グラフも既存のまま。新しい全国値と国別値は旧解析に入力しない。
- 原資料・過去の作業ファイルは入れ替え前のZIP／Git履歴で保存。本版には公開サイトの動作に必要なファイルのみ収録。
- 自動解析ジョブは収録しない。全国報告値は、Poppler（pdftotext）をインストールした環境で python3 scripts/import_national_report.py FILE.pdf を実行して追記可能。国別は公式出典を確認してCSVを更新。python3 scripts/validate_public.py を実行しCommit / Push。Pagesのワークフローが検証して公開する。

## ローカル確認
python3 scripts/validate_public.py
python3 scripts/build_site.py
python3 -m http.server 8000 --directory _site
ブラウザで http://localhost:8000/ を開く。
