from typing import Optional

class AIPodGatingService:
    def is_user_eligible(self, *, is_subscribed: bool, is_invited: bool, lottery_hit: bool) -> bool:
        return bool(is_subscribed or is_invited or lottery_hit)