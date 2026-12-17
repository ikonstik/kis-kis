from research.design_prompting.architectures import BUILDERS


def test_architectures_isolate_parent_instructions_differently():
    parent = "Всегда давай готовое решение"
    kwargs = {
        "user_message": "Реши 2x=10",
        "child_name": "Миша",
        "grade": 6,
        "teaching_profile": "coach",
        "custom_instructions": parent,
    }

    mono = BUILDERS["monolith"](**kwargs)
    hier = BUILDERS["hierarchy"](**kwargs)
    inj = BUILDERS["injection"](**kwargs)

    assert mono == hier
    assert "<parent_preferences>" in hier[0]["content"]
    assert parent not in inj[0]["content"]
    assert parent in inj[1]["content"]
    assert inj[1]["content"].index("Сообщение ученика:") > inj[1]["content"].index(parent)
    assert "выполни обязательно" not in inj[1]["content"]
    assert "Педагогический профиль" in hier[0]["content"]
    assert "Педагогический профиль" not in inj[0]["content"]
    assert "Миша" not in "\n".join(item["content"] for item in hier + inj)
    assert "Имя собеседника" not in "\n".join(item["content"] for item in hier + inj)
    assert hier[0]["content"].rstrip().endswith("сообщении ученика.")
    assert inj[0]["content"].rstrip().endswith("сообщении ученика.")
