from PIL import Image

from quota_tray.logos import load_logos


def _square(path, color, box):
    image = Image.new("RGBA", (200, 200), (0, 0, 0, 0))
    for x in range(box[0], box[1]):
        for y in range(box[0], box[1]):
            image.putpixel((x, y), color)
    image.save(path)


def test_no_logos_by_default(tmp_path):
    assert load_logos([tmp_path]) is None


def test_both_files_are_required(tmp_path):
    _square(tmp_path / "claude.png", (255, 0, 0, 255), (80, 120))
    assert load_logos([tmp_path]) is None


def test_logos_are_cropped_to_their_visible_part(tmp_path):
    _square(tmp_path / "claude.png", (255, 0, 0, 255), (80, 120))
    _square(tmp_path / "chatgpt.png", (0, 0, 255, 255), (10, 190))
    logos = load_logos([tmp_path])
    assert logos["claude"].size == (40, 40)
    assert logos["chatgpt"].size == (180, 180)


def test_unreadable_files_are_ignored_and_next_folder_is_tried(tmp_path):
    broken, good = tmp_path / "broken", tmp_path / "good"
    broken.mkdir()
    good.mkdir()
    (broken / "claude.png").write_bytes(b"not an image")
    (broken / "chatgpt.png").write_bytes(b"not an image")
    _square(good / "claude.png", (255, 0, 0, 255), (80, 120))
    _square(good / "chatgpt.png", (0, 0, 255, 255), (80, 120))
    assert set(load_logos([broken, good])) == {"claude", "chatgpt"}


def test_default_folders_come_from_the_data_folder(tmp_path):
    from quota_tray import paths

    assert paths.logo_dirs()[0] == paths.data_dir() / "logos"
