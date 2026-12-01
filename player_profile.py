"""Локальный профиль игрока и статистика."""
import json
import os
import shutil

USER_DATA_DIR = os.environ.get("LOCALAPPDATA")
if not USER_DATA_DIR:
    USER_DATA_DIR = os.path.join(os.path.expanduser("~"), ".pystrike")
PROFILE_PATH = os.path.join(USER_DATA_DIR, "PYSTRIKE", "profile.json")
PROFILE_DIR = os.path.join(USER_DATA_DIR, "PYSTRIKE", "profile")
LEGACY_PROFILE_PATH = os.path.join(os.path.dirname(os.path.abspath(__file__)), "profile.json")


class Profile:
    def __init__(self, path=None):
        self.path = path or PROFILE_PATH
        self.profile_dir = os.path.join(os.path.dirname(os.path.abspath(self.path)), "profile")
        self.nickname_path = os.path.join(self.profile_dir, "nickname.txt")
        self.nickname = "Игрок"
        self.avatar_path = ""
        self.rounds = 0
        self.rounds_won = 0
        self.kills = 0
        self.deaths = 0
        self.weapon_kills = {}
        self.load_error = ""
        self.save_error = ""
        self.load()

    def load(self):
        paths = [self.path]
        if os.path.abspath(self.path) == os.path.abspath(PROFILE_PATH):
            paths.append(LEGACY_PROFILE_PATH)
        for path in paths:
            try:
                with open(path, encoding="utf-8") as file:
                    saved = json.load(file)
                break
            except FileNotFoundError:
                continue
            except (OSError, ValueError) as exc:
                self.load_error = f"Не удалось загрузить профиль: {exc}"
                return
        else:
            return
        if not isinstance(saved, dict):
            self.load_error = "Файл профиля имеет неверный формат."
            return

        nickname = saved.get("nickname")
        if isinstance(nickname, str) and nickname.strip():
            self.nickname = nickname.strip()[:20]
        avatar_path = saved.get("avatar_path")
        if isinstance(avatar_path, str):
            self.avatar_path = avatar_path
        for key in ("rounds", "rounds_won", "kills", "deaths"):
            value = saved.get(key)
            if type(value) is int and value >= 0:
                setattr(self, key, value)
        weapon_kills = saved.get("weapon_kills")
        if isinstance(weapon_kills, dict):
            self.weapon_kills = {
                name: count for name, count in weapon_kills.items()
                if isinstance(name, str) and type(count) is int and count > 0
            }

    @property
    def favorite_weapon(self):
        if not self.weapon_kills:
            return "Нет данных"
        return max(self.weapon_kills, key=self.weapon_kills.get)

    def set_nickname(self, nickname):
        nickname = nickname.strip()[:20]
        if not nickname:
            return False
        self.nickname = nickname
        return True

    def save_avatar(self, source_path):
        extension = os.path.splitext(source_path)[1].lower() or ".img"
        destination = os.path.join(self.profile_dir, f"avatar{extension}")
        temporary = destination + ".tmp"
        previous = self.avatar_path

        try:
            os.makedirs(self.profile_dir, exist_ok=True)
            destination_key = os.path.normcase(os.path.abspath(destination))
            if os.path.normcase(os.path.abspath(source_path)) != destination_key:
                try:
                    shutil.copy2(source_path, temporary)
                    os.replace(temporary, destination)
                finally:
                    if os.path.exists(temporary):
                        os.remove(temporary)

            previous_key = os.path.normcase(os.path.abspath(previous)) if previous else ""
            profile_dir_key = os.path.normcase(os.path.abspath(self.profile_dir))
            if (previous and previous_key != destination_key
                    and os.path.dirname(previous_key) == profile_dir_key
                    and os.path.basename(previous).startswith("avatar.")):
                os.remove(previous)
            self.avatar_path = destination
        except OSError as exc:
            self.save_error = f"Не удалось сохранить аватар: {exc}"
            return False

        self.save_error = ""
        return True

    def record_kill(self, weapon):
        self.kills += 1
        if weapon:
            self.weapon_kills[weapon] = self.weapon_kills.get(weapon, 0) + 1

    def record_death(self):
        self.deaths += 1

    def record_round(self, won):
        self.rounds += 1
        if won:
            self.rounds_won += 1

    def save(self):
        data = {
            "nickname": self.nickname,
            "avatar_path": self.avatar_path,
            "rounds": self.rounds,
            "rounds_won": self.rounds_won,
            "kills": self.kills,
            "deaths": self.deaths,
            "weapon_kills": self.weapon_kills,
        }
        try:
            directory = os.path.dirname(self.path)
            if directory:
                os.makedirs(directory, exist_ok=True)
            os.makedirs(self.profile_dir, exist_ok=True)
            with open(self.path, "w", encoding="utf-8") as file:
                json.dump(data, file, ensure_ascii=False, indent=2)
            with open(self.nickname_path, "w", encoding="utf-8") as file:
                file.write(self.nickname)
        except OSError as exc:
            self.save_error = f"Не удалось сохранить профиль: {exc}"
            return False
        self.save_error = ""
        return True
