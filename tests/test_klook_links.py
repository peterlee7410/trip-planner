"""tools/klook_links.py 的離線測試（只組連結，不上網）：python -m pytest tests"""
import json
import sys
from pathlib import Path
from urllib.parse import quote

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import klook_links as kl  # noqa: E402


def test_clean_label_strips_parens_and_quantities():
    assert kl.clean_label("清水寺（夜間參拜）") == "清水寺"
    assert kl.clean_label("伊根灣遊覽船 ×2") == "伊根灣遊覽船"
    assert kl.clean_label("嵐山月灯路 2 張") == "嵐山月灯路"
    assert kl.clean_label("  天橋立 View Land（來回）×2  ") == "天橋立 View Land"


def test_build_links_only_tickets_and_dedupes():
    trip = {"costs": [
        {"cat": "交通", "label": "JR 關西廣域券 5 日（10/15–10/19）"},
        {"cat": "門票與活動", "label": "清水寺（夜間參拜）"},
        {"cat": "門票與活動", "label": "清水寺 ×2"},          # 清理後同 query，去重
        {"cat": "門票與活動", "label": "東大寺大佛殿"},
        {"cat": "其他", "label": "京都住宿稅"},
        {"cat": "門票與活動", "label": "（未定）"},            # 清理後為空，略過
    ]}
    links = kl.build_links(trip, checked_at="2026-12-12")
    assert [x["query"] for x in links] == ["清水寺", "東大寺大佛殿"]
    assert links[0]["label"] == "清水寺（夜間參拜）"
    assert all(x["checkedAt"] == "2026-12-12" for x in links)


def test_url_encoding():
    links = kl.build_links({"costs": [{"cat": "門票與活動", "label": "天橋立 View Land"}]},
                           checked_at="2026-12-12")
    assert links[0]["url"] == "https://www.klook.com/zh-TW/search/?query=" + quote("天橋立 View Land")
    assert "%20" in links[0]["url"]


def test_write_links_creates_research_dir(tmp_path):
    (tmp_path / "trip.json").write_text(json.dumps(
        {"costs": [{"cat": "門票與活動", "label": "宇治平等院"}]}, ensure_ascii=False),
        encoding="utf-8")
    links = kl.write_links(tmp_path)
    saved = json.loads((tmp_path / "research" / "klook-links.json").read_text(encoding="utf-8"))
    assert saved == links and saved[0]["query"] == "宇治平等院"


def test_cli_keyword_mode(capsys):
    assert kl.main(["清水寺", "門票"]) == 0
    out = capsys.readouterr().out.strip()
    assert out == "https://www.klook.com/zh-TW/search/?query=" + quote("清水寺 門票")
