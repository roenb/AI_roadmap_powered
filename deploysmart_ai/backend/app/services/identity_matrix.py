from typing import List, Dict, Any

class IdentityMatrix:
    def __init__(self, db_session):
        self.db = db_session

    async def update_matrix_from_history(self, user_id: str, skills: List[str]):
        for skill in skills:
            sql_freq = "INSERT INTO skill_matrix (skill_name, frequency) VALUES (:s, 1) ON CONFLICT (skill_name) DO UPDATE SET frequency = skill_matrix.frequency + 1"
            await self.db.execute(sql_freq, {"s": skill})
            for related in [s for s in skills if s != skill]:
                sql_dep = "INSERT INTO skill_dependencies (skill_a, skill_b, weight) VALUES (:a, :b, 1) ON CONFLICT DO UPDATE SET weight = weight + 1"
                await self.db.execute(sql_dep, {"a": skill, "b": related})

    def get_persona_match(self, user_title: str, ad_targets: List[str]) -> str:
        if 'decision maker' in str(ad_targets).lower():
            return 'Strategic Architect'
        return 'Operational Monitor'