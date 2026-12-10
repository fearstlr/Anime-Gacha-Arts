"""Regressões do arquivo único de imagens (imagens.json)."""
import json
from pathlib import Path
from unittest.mock import patch

from game import GameService

ROOT = Path(__file__).resolve().parent
STORIES = ("STORY", "BLEACH_STORY", "NARUTO_STORY", "ONE_PIECE_STORY", "HUNTER_X_HUNTER_STORY", "KIMETSU_STORY", "JUJUTSU_STORY", "ONE_PUNCH_MAN_STORY")


def _imagens():
    return json.loads((ROOT / "imagens.json").read_text(encoding="utf-8"))


def test_every_character_has_a_slot_or_is_explicitly_waiting_for_art():
    characters = json.loads((ROOT / "characters.json").read_text(encoding="utf-8"))["characters"]
    slots = _imagens()["personagens"]
    pending = {c["id"] for c in characters if c.get("image_pending") is True}
    assert pending == set()
    missing = {c["id"] for c in characters if c["id"] not in slots}
    assert missing == {
        "seiya_pegaso_bronze", "shiryu_dragao_bronze", "hyoga_cisne_bronze",
        "shun_andromeda_bronze", "ikki_fenix_bronze", "seiya_sagitario_ouro",
        "shiryu_libra_ouro", "hyoga_aquario_ouro", "shun_virgem_ouro",
        "ikki_leao_ouro", "seiya_pegaso_divino", "shiryu_dragao_divino",
        "hyoga_cisne_divino", "shun_andromeda_divino", "ikki_fenix_divino",
    }
    assert [key for key in slots if key not in {c["id"] for c in characters}] == []
    assert all(c["id"] not in slots for c in characters if c.get("image_pending"))


def test_might_guy_and_rock_lee_use_their_uploaded_art():
    base = "https://raw.githubusercontent.com/fearstlr/Anime-Gacha-Arts/main/"
    slots = _imagens()["personagens"]
    assert slots["guy_eighth_gate"] == base + "guy_eighth_gate.jpg"
    assert slots["lee_five_gates"] == base + "lee_five_gates.jpg"


def test_every_story_enemy_has_a_slot_in_imagens_json():
    slots = _imagens()["inimigos"]
    names = {m["enemy"] for story in STORIES for m in getattr(GameService, story) if m.get("enemy")}
    assert sorted(names - set(slots)) == []


def test_characters_json_no_longer_holds_image_fields():
    characters = json.loads((ROOT / "characters.json").read_text(encoding="utf-8"))["characters"]
    assert not any("image" in c or "local_image" in c for c in characters)


def test_loader_applies_links_local_files_and_enemy_images(tmp_path):
    chars = json.loads((ROOT / "characters.json").read_text(encoding="utf-8"))
    (tmp_path / "characters.json").write_text(json.dumps(chars), encoding="utf-8")
    first, second = chars["characters"][0]["id"], chars["characters"][1]["id"]
    (tmp_path / "imagens.json").write_text(json.dumps({
        "_como_usar": ["ignorado"],
        "personagens": {first: "https://exemplo.com/a.png", second: "foto.jpg"},
        "inimigos": {"Raditz": "https://exemplo.com/raditz.png", "Nappa": ""},
    }), encoding="utf-8")
    game = GameService(object(), str(tmp_path / "characters.json"))
    assert game.by_id[first]["image"] == "https://exemplo.com/a.png"
    assert game.by_id[second]["local_image"] == "foto.jpg" and "image" not in game.by_id[second]
    assert game.enemy_image({"enemy": "Raditz"}) == "https://exemplo.com/raditz.png"
    assert game.enemy_image({"enemy": "Nappa"}) is None


def test_missing_or_broken_imagens_json_does_not_break_the_bot(tmp_path):
    chars = json.loads((ROOT / "characters.json").read_text(encoding="utf-8"))
    (tmp_path / "characters.json").write_text(json.dumps(chars), encoding="utf-8")
    assert GameService(object(), str(tmp_path / "characters.json")).images == {"personagens": {}, "inimigos": {}, "banners": {}}
    (tmp_path / "imagens.json").write_text("{ isto não é json", encoding="utf-8")
    assert GameService(object(), str(tmp_path / "characters.json")).images == {"personagens": {}, "inimigos": {}, "banners": {}}
    (tmp_path / "imagens.json").write_text("[1, 2]", encoding="utf-8")
    assert GameService(object(), str(tmp_path / "characters.json")).images == {"personagens": {}, "inimigos": {}, "banners": {}}


def test_shipped_game_uses_repository_art_for_characters_and_enemies():
    game = GameService(object(), str(ROOT / "characters.json"))
    prefix = "https://raw.githubusercontent.com/fearstlr/Anime-Gacha-Arts/"
    assert game.by_id["goku_comum"]["image"].startswith(prefix)
    # Os inimigos agora também têm arte no imagens.json; sem arte, o bot continua funcionando sem imagem.
    assert game.enemy_image(game.STORY[0]).startswith(prefix)


def test_malenia_uses_direct_image_from_art_repository():
    expected = "https://raw.githubusercontent.com/fearstlr/Anime-Gacha-Arts/main/malenia.jpg"
    images = _imagens()["personagens"]
    game = GameService(object(), str(ROOT / "characters.json"))
    assert images["malenia_lamina_de_miquella"] == expected
    assert game.by_id["malenia_lamina_de_miquella"]["image"] == expected



def test_majin_vegeta_uses_direct_image_from_art_repository():
    expected = "https://raw.githubusercontent.com/fearstlr/Anime-Gacha-Arts/main/vegeta_majin.jpg?v=2"
    images = _imagens()["personagens"]
    game = GameService(object(), str(ROOT / "characters.json"))
    assert images["vegeta_majin"] == expected
    assert game.by_id["vegeta_majin"]["image"] == expected
    # Reproduz a busca exata feita por `&personagem Majin Vegeta`.
    found = game.find_character("Majin Vegeta")
    assert found["id"] == "vegeta_majin"
    assert found["image"] == expected



def test_new_banner_manifest_entries_use_only_official_github_art_urls():
    data = _imagens()
    prefix = "https://raw.githubusercontent.com/fearstlr/Anime-Gacha-Arts/"
    assert all(not value or value.startswith(prefix) for value in data["banners"].values())


def test_banner_images_are_registered_with_the_exact_art_repository_filenames():
    images = _imagens()["banners"]
    base = "https://raw.githubusercontent.com/fearstlr/Anime-Gacha-Arts/main/"
    assert images == {
        "comum": base + "banner_comum.png",
        "divino": base + "banner_divino.png",
        "hexatombe_vampiros": base + "banner_hexatombe_vampiros.png",
    }


def test_madara_and_obito_uploaded_art_mappings_are_preserved():
    slots = _imagens()["personagens"]
    assert slots["madara_edo"].endswith("madara_edo_tensei.jpg")
    assert slots["madara_susanoo"].endswith("madara_susanoo_perfeito.jpg")
    assert slots["madara_rinnegan"].endswith("madara_rinnegan.jpg")
    assert slots["madara_seis_caminhos"].endswith("madara_seis_caminhos.jpg")
    assert slots["obito_mascara_laranja"].endswith("obito_mascara_laranja.jpg")
    assert slots["obito_mascara_branca"].endswith("obito_mascara_branca.jpg")
    assert slots["obito_jinchuuriki"].endswith("obito_jinchuuriki_dez_caudas.jpg")
