# problem_model

from dataclasses import dataclass

@dataclass
class Problem:
    year: str
    round: str
    session: str
    number: str
    content: str
    main_category: str
    sub_category: str
    name_category: str
    keyword: str = ""
    detail_items: str = ""
    table: str = ""
    image: str = ""

