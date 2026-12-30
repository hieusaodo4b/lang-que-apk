"""Chỉ số nhân vật: IQ, Danh vọng, Sức mạnh, Thể lực, chỉ số cộng thêm từ trang bị và các công thức dùng chúng.

Chỉ số gốc nằm trong PlayerState và được lưu cùng tiến trình chơi. Chỉ số từ trang bị luôn tính lại từ bộ đồ
đang mặc, không lưu, nên không bao giờ bị cộng chồng.
"""
from __future__ import annotations

from datetime import datetime

from . import data
from .state import PlayerState


class PlayerStats:
    """`emit` nhận sự kiện "stats_changed", `gain_exp` cộng EXP. Client chỉ đọc thì không cần truyền."""

    def __init__(self, state: PlayerState, clock, emit=lambda kind, **info: None, gain_exp=lambda amount: None):
        self.state, self.clock, self._emit, self._gain_exp = state, clock, emit, gain_exp
        self.neighbours: dict[str, str] = {}      # linh phù con giáp -> tên một người đang ở trong làng có nó, engine cập nhật
        self.sign_shift = 0.0                     # lệnh thử /canh vặn đồng hồ canh đi bao nhiêu, không lưu

    # ================================================== EXP và 5 chỉ số phát triển
    def add_exp(self, pct_amount: float) -> None:
        """Cộng `pct_amount` phần trăm của thanh EXP hiện tại (IQ cộng thêm sau), đủ 100% thì tự lên cấp."""
        if pct_amount > 0:
            self._gain_exp(max(1, round(data.exp_to_next(self.state.level) * pct_amount / 100)))
            self._changed("exp")

    def add_skill_progress(self, skill_key: str, pct_amount: float, auto_level_up: bool = True) -> int:
        """Cộng tiến độ cho một chỉ số, trả về số cấp vừa tăng.

        `auto_level_up=False` để % cộng dồn vượt 100%, dùng cho Sức mạnh.
        """
        skill, gained = self.state.skills[skill_key], 0
        if pct_amount <= 0:
            return 0
        skill["pct"] = round(skill["pct"] + pct_amount, 4)
        while auto_level_up and skill["pct"] >= 100 and skill["lv"] < data.SKILL_MAX:
            skill["lv"], skill["pct"], gained = skill["lv"] + 1, round(skill["pct"] - 100, 4), gained + 1
        self._changed(skill_key, gained)
        return gained

    def practice(self, skill_key: str, amount: float) -> float:
        """Luyện tập trong lúc chơi: cấp càng cao càng chậm lên. Trả về % vừa cộng."""
        steady = skill_key == "strength"               # Sức mạnh cộng đều và không tự lên cấp
        pct = amount if steady else amount / self.state.skills[skill_key]["lv"]
        self.add_skill_progress(skill_key, pct, auto_level_up=not steady)
        return pct

    def _changed(self, stat: str, gained: int = 0) -> None:
        self._emit("stats_changed", stat=stat, gained=gained)

    # ================================================== Thể lực
    @property
    def stamina(self) -> int:
        """Thể lực lúc này, đã tính phần tự hồi (kể cả khi tắt game)."""
        state = self.state
        rested = int(max(0.0, self.clock() - state.stamina_at) // data.STAMINA_SECONDS)
        return min(state.stamina_max, state.stamina + rested)

    def _set_stamina(self, value: int) -> None:
        state, now = self.state, self.clock()
        odd = max(0.0, now - state.stamina_at) % data.STAMINA_SECONDS       # giữ phần giây lẻ đang hồi dở
        state.stamina_at = now if self.stamina >= state.stamina_max else now - odd
        state.stamina = max(0, min(state.stamina_max, value))
        self._changed("stamina")

    def consume_stamina(self, amount: int) -> bool:
        """Trừ Thể lực nếu đủ. Không đủ thì trả về False và không trừ gì."""
        if amount < 0:
            raise ValueError("amount phải >= 0")
        if self.stamina < amount:
            return False
        self._set_stamina(self.stamina - amount)
        return True

    def recover_stamina(self, amount: int) -> int:
        """Hồi Thể lực, trả về lượng thực sự hồi được."""
        before = self.stamina
        self._set_stamina(before + max(0, amount))
        return self.stamina - before

    # ================================================== trang bị
    @staticmethod
    def recalculate_gear_bonuses(equipped_items, forged: dict | None = None) -> dict:
        """Tổng chỉ số của danh sách trang bị và thú cưng. `forged`: bậc rèn của từng vũ khí."""
        total, forged = dict.fromkeys(data.GEAR_STATS, 0), forged or {}
        for item_id in equipped_items:
            for key, amount in zip(data.GEAR_STATS, data.gear_values(item_id, forged.get(item_id, 0))):
                total[key] += amount
        return total

    @property
    def bonuses(self) -> dict:
        return self.recalculate_gear_bonuses(self.state.equipped.values(), self.state.forged)

    # ================================================== công thức cho gameplay
    @property
    def iq_points(self) -> int:
        """Số điểm IQ được tính vào EXP: IQ khởi đầu là 1 nên chưa cộng gì."""
        return min(self.state.skills["iq"]["lv"] - 1, data.IQ_EXP[1])

    def get_exp(self, amount: int) -> int:
        """EXP nhận được sau khi IQ cộng thêm, bỏ phần lẻ (engine cộng dồn phần lẻ cho lần sau)."""
        return amount * (data.IQ_EXP[0] + self.iq_points) // data.IQ_EXP[0]

    def get_work_speed_multiplier(self) -> float:
        """Nhân vào thời gian chờ: 1.0 là bình thường, 0.8 là nhanh hơn 20%. Không xuống dưới một nửa."""
        return max(0.5, 100 / (100 + self.bonuses["work_speed"]))

    def get_attack_cooldown(self, weapon_type: str = "") -> float:
        """Số giây giữa hai đòn. Tốc độ chỉ làm cung bắn nhanh hơn."""
        cooldown = data.WEAPONS[weapon_type].cooldown
        return cooldown * self.get_work_speed_multiplier() if data.WEAPONS[weapon_type].style == "arrow" else cooldown

    def get_equipment_cost(self, thoc: int) -> int:
        """Công thợ khi chế tạo trang bị hoặc rèn vũ khí, bớt theo bậc Luyện kim."""
        names = [name for _need, name in data.ALCHEMY_RANKS]
        rank = names.index(self.state.alchemy_rank) if self.state.alchemy_rank in names else 0
        return round(thoc * (1 - data.ALCHEMY_CUT * rank))

    # ================================================== Trời Làng
    def skies(self, count: int = 4) -> list[tuple]:
        """Trời ở Nông Trại lúc này và mấy lượt kế tiếp: (kiểu trời, còn mấy giây nữa thì tới); lượt đầu là số giây còn lại của nó."""
        now = self.clock() + self.state.sky_shift
        rows = data.skies(now, count)
        return [(rows[0][0], rows[0][1] + data.SKY_SECONDS - now), *((sky, begin - now) for sky, begin in rows[1:])]

    def sky_at(self, when: float):
        """Trời lúc `when`, None nếu xa hơn khung dự báo."""
        return data.skies(when + self.state.sky_shift)[0][0] if when < self.clock() + self.skies()[-1][1] + data.SKY_SECONDS else None

    def mutation(self, plot) -> str:
        """Cây ở ô này hóa giống gì lúc chín, rỗng là cây thường."""
        return data.mutation(plot.crop, plot.planted_at, plot.ready_at, self.state.sky_shift) if plot.watered_at else ""

    # ================================================== 12 con giáp
    @property
    def sign(self) -> tuple:
        """(con giáp của canh này, canh còn mấy giây)."""
        return data.sign_at(self.clock() + self.sign_shift)

    def sign_giver(self, key: str) -> str:
        """Tên người có linh phù này, tính mình trước; rỗng là trong làng chưa ai có."""
        return self.state.name or "bạn" if key in self.state.signs else self.neighbours.get(key, "")

    def boon(self, key: str) -> float:
        """Bùa của con giáp này lúc này cho mình bao nhiêu; 0 là không phải canh của nó hoặc chưa ai có linh phù."""
        sign = self.sign[0]
        if sign.id != key:
            return 0.0
        return sign.own if key in self.state.signs else sign.share if key in self.neighbours else 0.0

    # ================================================== dựng lại làng và Sổ làng
    @property
    def forge_top(self) -> int:
        """Rèn được tới bậc mấy."""
        return len(data.FORGE) if "lo_ren" in self.state.built else data.FORGE_FREE

    def get_forge_cost(self, thoc: int) -> int:
        """Công rèn: bớt theo bậc Luyện kim, có Lò rèn thì bớt thêm."""
        cost = self.get_equipment_cost(thoc)
        return round(cost * (1 - data.FORGE_CUT)) if "lo_ren" in self.state.built else cost

    def tree_wait(self, index: int) -> float:
        """Cây quýt này còn mấy giây mới có trái; đồng hồ máy chỉnh lùi cũng không kẹt."""
        left = self.state.orchard[index] - self.clock()
        return left if 0 < left <= data.ORCHARD_SECONDS else 0.0

    def book_found(self, page: str) -> list:
        """Những thứ đã có trong một trang Sổ làng."""
        state = self.state
        if page == "vo":
            return [key for key in data.ARTS if self.art_rank(key)]
        owned = {"ca": state.fish_log, "cay": state.crop_log, "mon": state.cooked, "quai": state.beaten}.get(page) or state.wardrobe * (page in ("thu", "do"))
        owned = set(owned)
        return [key for key in data.book_entries(page) if key in owned]

    @property
    def boar_done(self) -> bool:
        """Hôm nay đã nộp thịt heo cho Bá hộ Tèo chưa."""
        return self.state.boar_day == datetime.fromtimestamp(self.clock()).strftime("%Y-%m-%d")

    @property
    def boar_ready(self) -> bool:
        return self.state.count("thit_heo_rung") >= data.BOAR_MEAT and not self.boar_done

    def book_ready(self, page: str) -> bool:
        """Trang này có mốc đã đạt mà chưa nhận quà."""
        marks, done = data.BOOK[page].marks, self.state.book.get(page, 0)
        return done < len(marks) and len(self.book_found(page)) >= marks[done]

    def award_title(self, title: str) -> None:
        """Trao một danh hiệu riêng và đeo luôn; đã có rồi thì thôi, để người chơi tự chọn."""
        if title not in self.state.titles:
            self.state.titles.append(title)
            self.state.title = title

    def get_rare_drop_chance(self, base_rate: float) -> float:
        """Mỗi điểm May mắn tăng 1% của tỉ lệ gốc."""
        return max(0.0, min(1.0, base_rate * (1 + self.bonuses["luck"] / 100) * (1 + self.boon("ran"))))

    @property
    def strength_bonus(self) -> float:
        """Phần sát thương thêm nhờ % Sức mạnh cộng dồn: 100% đầu được gần 3%, càng về sau càng chậm, không vượt quá 60%."""
        most, half = data.STRENGTH_PCT
        pct = self.state.skills["strength"]["pct"]
        return most * pct / (pct + half)

    def get_total_attack(self, weapon_type: str = "", forged: int | None = None) -> int:
        """Sát thương trung bình của một cú trúng. `weapon_type` là mã vũ khí, "" là tay không."""
        skills = self.state.skills
        if forged is None:
            forged = self.state.forged.get(weapon_type, 0)
        power = data.hit_power(weapon_type, skills["strength"]["lv"], forged)
        power *= 1 + self.strength_bonus
        mastery = data.WEAPON_SKILL.get(weapon_type)
        if mastery:
            power *= 1 + 0.03 * (skills[mastery]["lv"] - 1 + skills[mastery]["pct"] / 100)
        return max(1, round(power * (1 + 0.02 * data.gear_values(weapon_type, forged)[0])))

    # ================================================== vũ khí đang dùng và võ công
    def _best_arm(self, family) -> str:
        """Món mạnh nhất đang có trong nhóm này; món đang cầm được ưu tiên. Rỗng nếu chưa có món nào."""
        owned = [key for key in family if key in self.state.wardrobe]
        worn = self.state.equipped["weapon"]
        return worn if worn in owned else max(owned, key=lambda key: self.get_total_attack(key) / data.WEAPONS[key].cooldown, default="")

    @property
    def arm(self) -> str:
        """Món đang cầm, cũng là món đánh ra: cầm kiếm thì chỉ chém gần, muốn bắn xa phải cầm cung. Rỗng là tay không."""
        worn = self.state.equipped["weapon"]
        return worn if worn in data.WEAPONS else ""

    @property
    def other_arm(self) -> str:
        """Món để đổi nhanh: đang cầm cung thì là kiếm hoặc đao mạnh nhất trong Tủ đồ, còn lại thì là cung mạnh nhất. Rỗng nếu không có gì để đổi."""
        first, second = (data.BLADES, data.BOWS) if self.arm in data.BOWS else (data.BOWS, data.BLADES)
        found = self._best_arm(first) or self._best_arm(second)
        return "" if found == self.arm else found

    @property
    def rod(self):
        """Cần câu tốt nhất đang có (data.Rod), None nếu chưa làm cây nào. Không cần cầm trên tay."""
        return next((rod for rod in reversed(tuple(data.RODS.values())) if rod.id in self.state.wardrobe), None)

    @property
    def pet(self):
        """Thú cưng đang dắt theo (data.Pet), None nếu không có."""
        return data.PETS.get(self.state.equipped["pet"])

    def get_pet_hp(self, pet_id: str) -> int:
        """Máu tối đa của thú cưng, theo cấp của chính nó."""
        return data.pet_hp(pet_id, self.state.pet_level(pet_id))

    def get_pet_boost(self, pet_id: str) -> float:
        """Chiêu riêng mạnh gấp mấy lần nhờ tiến hóa."""
        return 1 + data.PET_BOOST * self.state.pet_form(pet_id)

    def get_pet_crow(self, pet_id: str) -> int:
        """Gáy Vang hồi bao nhiêu Nội lực."""
        base, more = data.PET_CROW
        return round((base + more * self.state.pet_level(pet_id)) * self.get_pet_boost(pet_id))

    @property
    def best_power(self) -> float:
        """Sức đánh mỗi giây của món mạnh nhất đang có; thú cưng và bùa Gò Ma ăn theo số này nên đổi vũ khí không làm chúng yếu đi."""
        return max(self.get_total_attack(arm) / data.WEAPONS[arm].cooldown for arm in (self.arm, self._best_arm(data.BLADES), self._best_arm(data.BOWS)))

    def get_pet_power(self, pet_id: str) -> float:
        """Sát thương trung bình một đòn của thú cưng: một phần sức đánh mỗi giây của món mạnh nhất chủ đang có."""
        pet = data.PETS[pet_id]
        return self.best_power * pet.cooldown * pet.part * data.pet_share(self.state.pet_level(pet_id)) * (1 + self.boon("cho"))

    def art_weapon(self, art_id: str) -> str | None:
        """Món mạnh nhất đã rèn đủ bậc để tung chiêu này. None nếu chiêu chưa mở."""
        ready = self._art_arms(art_id)
        return max(ready, key=lambda key: self.get_art_power(art_id, key), default=None)

    def art_arm(self, art_id: str) -> str | None:
        """Món dùng để tung chiêu ngay lúc này: món đang cầm, chiêu tay không thì luôn dùng được. None là phải đổi món khác."""
        ready = self._art_arms(art_id)
        return "" if "" in ready else self.arm if self.arm in ready else None

    def _art_arms(self, art_id: str) -> list:
        """Những món trong Tủ đồ tung được chiêu này."""
        art, state = data.ARTS[art_id], self.state
        if art.family == "fist":
            return [""] if state.skills["drunken_fist"]["lv"] >= art.forged else []
        family = (art.weapon,) if art.weapon else {"blade": data.BLADES, "bow": data.BOWS}.get(art.family, data.WEAPONS)
        return [key for key in family if key and key in state.wardrobe and state.forged.get(key, 0) >= art.forged]

    def art_rank(self, art_id: str) -> int:
        """0 là chưa mở, mở rồi thì từ bậc 1."""
        return 0 if self.art_weapon(art_id) is None else self.state.arts.get(art_id, 1)

    def get_art_power(self, art_id: str, weapon: str) -> float:
        """Sức đánh gốc của chiêu, chưa nhân hệ số từng nhát."""
        slow = min(1.0, data.ART_PACE / data.WEAPONS[weapon].cooldown) if weapon in data.BLADES else 1       # rìu nặng tay nhưng chậm: chiêu không được hưởng trọn
        return self.get_total_attack(weapon) * slow * (1 + data.ART_BONUS * (self.state.arts.get(art_id, 1) - 1))

    def get_damage_taken(self, damage: float) -> float:
        """Sát thương còn lại sau khi trừ Phòng thủ."""
        return damage * 100 / (100 + 2 * self.bonuses["bonus_defense"])

    # ================================================== hồ sơ
    def start_profile(self) -> bool:
        """Ghi ngày tạo và đồng bộ chỉ số theo cấp. Trả về True nếu có thay đổi cần lưu."""
        state, before = self.state, (self.state.created_at, self.state.skills["strength"]["lv"], self.state.stamina_at)
        now = self.clock()
        if state.name and not state.created_at:
            state.created_at = datetime.fromtimestamp(now).strftime("%Y-%m-%d %H:%M:%S")
        state.skills["strength"]["lv"] = max(state.skills["strength"]["lv"], state.level)
        state.crafted = max(state.crafted, sum(state.forged.values()))      # file lưu cũ đã rèn từ trước
        if state.stamina_at > now:                     # đồng hồ máy từng bị chỉnh tới rồi chỉnh lùi
            state.stamina_at = now
        return before != (state.created_at, state.skills["strength"]["lv"], state.stamina_at)

    def level_up(self) -> None:
        """Mỗi lần lên cấp: Sức mạnh +1, Thể lực tối đa tăng và hồi đầy."""
        self.state.skills["strength"]["lv"] += 1
        self.state.stamina_max += data.STAMINA_PER_LEVEL
        self.recover_stamina(self.state.stamina_max)

    def refresh_ranks(self) -> None:
        """Danh hiệu theo số Thóc từng có, bậc nghề theo số lần làm trang bị. Chỉ tăng, không tụt."""
        state = self.state
        names = [name for _need, name in data.TITLES]
        state.wealth = self._best(data.TITLES, state.thoc, state.wealth if state.wealth in names else state.title if state.title in names else "")
        if not state.title or state.title in names:       # đang đeo danh hiệu theo Thóc thì lên theo
            state.title = state.wealth
        elif state.title not in state.titles:             # file lưu cũ chưa có danh sách
            state.titles.append(state.title)
        state.alchemy_rank = self._best(data.ALCHEMY_RANKS, state.crafted, state.alchemy_rank)

    @staticmethod
    def _best(table, amount: int, current: str) -> str:
        names = [name for _need, name in table]
        reached = sum(amount >= need for need, _name in table) - 1
        if current and current not in names:           # danh hiệu đặc biệt được trao riêng thì giữ nguyên
            return current
        return names[max(reached, names.index(current) if current else 0)]

    def format_skill(self, skill_key: str) -> str:
        skill = self.state.skills[skill_key]
        return f"{skill['lv']}+{skill['pct']:.1f}%"

    def profile_rows(self) -> list[tuple[str, str]]:
        """Các dòng của bảng Hồ sơ: (nội dung, lời giải thích khi rê chuột)."""
        state, gear, skill = self.state, self.bonuses, self.format_skill
        rank_cut = round(100 * (1 - self.get_equipment_cost(100_000) / 100_000))
        faster = round((1 - self.get_work_speed_multiplier()) * 100)
        return [
            (f"Tình trạng hôn nhân: {state.marital_status}", "Chưa có tính năng kết hôn."),
            (f"Ngày tạo: {state.created_at}", "Ngày nhân vật vào làng."),
            (f"IQ: {skill('iq')}", f"Đáp đúng câu hỏi của Thầy tư móm để tăng. Đang thêm {100 * self.iq_points / data.IQ_EXP[0]:g}% EXP."),
            (f"Danh vọng: {skill('fame')}", "Tăng khi nhận thưởng nhiệm vụ của Năm nổ."),
            (f"Sức mạnh: {skill('strength')}", "Tập ở Bờ Sông Luyện Võ để tăng, lên cấp được thêm 1. "
             f"Phần % đang thêm {100 * self.strength_bonus:.1f}% sát thương, nhiều nhất {data.STRENGTH_PCT[0]:.0%}."),
            (f"Hỗ trợ : Tấn công +{gear['bonus_attack']}, P.thủ +{gear['bonus_defense']}",
             "Theo vũ khí đang cầm, rèn lên bậc thì tăng thêm."),
            (f"HP: {data.fmt_money(data.max_hp(state.level))}",
             f"Máu khi đánh quái: gốc {data.fmt_money(data.HUNT_HP[0])}, mỗi cấp thêm {data.HUNT_HP[1]}."),
            (f"Thể lực: {self.stamina}/{state.stamina_max}",
             f"Tự hồi 1 điểm mỗi {data.STAMINA_SECONDS} giây, ăn uống hồi nhanh hơn."),
            (f"Điểm rèn luyện: {state.training_points}",
             f"Tập ở Bờ Sông Luyện Võ. Cứ {data.TRAIN_STEP} điểm thì Thể lực tối đa tăng 1."),
            (f"Sang trọng: +{gear['luxury']}đ", "Từ trang bị và thú cưng."),
            (f"May mắn: +{gear['luck']}đ", f"Từ trang bị và thú cưng. Quái dễ rơi nguyên liệu hơn {gear['luck']}%."),
            (state.title, f"Đổi danh hiệu trong Sổ làng (phím L). Có theo số Thóc nhiều nhất từng có, từ Tàng Kinh Các và từ Sổ làng."),
            (f"Hung hăng : {state.aggression}", "Số lần hạ boss."),
            (state.alchemy_rank, f"Đã làm trang bị {state.crafted} lần ở Nhà HTX. Công thợ làm trang bị giảm {rank_cut}%."),
            (f"Điểm nạp tích lũy: {state.topup_points}", "Chưa có tính năng nạp."),
            (f"Tốc độ làm việc: +{gear['work_speed']}", f"Từ trang bị và thú cưng. Bắn cung và cây lớn nhanh hơn {faster}%."),
            (f"Xạ tiễn: {skill('archery')}", "Tăng khi bắn trúng quái bằng cung. Làm cung mạnh hơn."),
            (f"Túy quyền: {skill('drunken_fist')}", "Tăng khi đánh tay không hoặc đấm bao cát. Làm nắm đấm mạnh hơn."),
        ]

    def card(self) -> dict:
        """Những gì người khác được xem về mình. Không có tiền bạc, túi đồ hay Thể lực."""
        state, gear = self.state, self.bonuses
        weapon, pet = state.equipped.get("weapon", ""), state.equipped.get("pet", "")
        rank, arts = state.forged.get(weapon, 0), [data.ARTS[key].name for key in state.art_slots if key in data.ARTS]
        best = next((data.MODES[mode].name for mode in reversed(data.MODES) if mode in state.tower_passed), "")
        rows = [
            f"HP: {data.fmt_money(data.max_hp(state.level))}",
            f"Vũ khí: {data.ITEMS[weapon].name if weapon else 'tay không'}" + (f" +{rank}" if rank else ""),
            f"Hỗ trợ: Tấn công +{gear['bonus_attack']}, P.thủ +{gear['bonus_defense']}",
            f"Võ công: {', '.join(arts) or 'chưa có'}",
            f"Thú cưng: {state.pet_name(pet)} cấp {state.pet_level(pet)}" if pet else "Thú cưng: không dắt theo",
            f"Sang trọng +{gear['luxury']}đ, May mắn +{gear['luck']}đ",
            f"Đã hạ {state.aggression} boss",
            f"Tàng Kinh Các: đã hạ {data.NPCS['cac_chu'].name}, mức {best}" if best else f"Tàng Kinh Các: chưa hạ được {data.NPCS['cac_chu'].name}",
            f"Linh phù con giáp: {len(state.signs)}/{len(data.SIGNS)}",
        ]
        return {"name": state.name, "level": state.level, "title": state.title, "look": {**state.equipped, "pet": state.pet_skin(pet) if pet else ""}, "rows": rows}
