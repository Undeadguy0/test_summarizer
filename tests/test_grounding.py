from api.grounding import RawTask, ground_tasks, verify_assignee, verify_deadline

from conftest import TZ_CONTROL


def task(title, assignee=None, deadline=None, evidence=""):
    return RawTask(title=title, assignee=assignee, deadline=deadline, evidence=evidence)


class TestControlExample:
    """Главный тест ТЗ: общий срок релиза не должен «наезжать» на задачи."""

    def test_release_date_is_not_moved_to_tasks(self):
        tasks, report = ground_tasks(
            [
                task("Подготовить макет", "Аня", "в пятницу", "Аня подготовит макет"),
                task("Проверить форму", "Борис", "до пятницы", "Борис проверит форму"),
            ],
            TZ_CONTROL,
        )
        assert [t.as_dict() for t in tasks] == [
            {"title": "Подготовить макет", "assignee": "Аня", "deadline": None},
            {"title": "Проверить форму", "assignee": "Борис", "deadline": None},
        ]
        assert report.deadlines_dropped == 2
        assert report.assignees_dropped == 0
        assert report.tasks_kept == 2

    def test_deadline_dropped_even_if_whole_transcript_quoted(self):
        tasks, _ = ground_tasks(
            [task("Подготовить макет", "Аня", "в пятницу", TZ_CONTROL)],
            TZ_CONTROL,
        )
        assert tasks[0].deadline is None
        assert tasks[0].assignee == "Аня"

    def test_deadline_in_same_clause_is_kept(self):
        transcript = "Релиз 15 января. Мария подготовит сценарий онбординга к 26 декабря."
        tasks, _ = ground_tasks(
            [task("Подготовить сценарий онбординга", "Мария", "к 26 декабря",
                  "Мария подготовит сценарий онбординга к 26 декабря")],
            transcript,
        )
        assert tasks[0].deadline == "к 26 декабря"
        assert tasks[0].assignee == "Мария"


class TestAssignee:
    def test_keeps_name_from_quote(self):
        assert verify_assignee("Игорь", "Игорь обновит документацию API") is True

    def test_drops_name_missing_from_quote(self):
        assert verify_assignee("Игорь", "Документацию обновит коллега") is False

    def test_generic_actors_are_not_assignees(self):
        assert verify_assignee("команда", "Команда обновит документацию") is False
        assert verify_assignee("все", "Все обновят документацию") is False

    def test_unconfirmed_assignee_is_removed(self):
        tasks, report = ground_tasks(
            [task("Обновить документацию", "Игорь", None, "Документацию обновит коллега")],
            "Документацию обновит коллега",
        )
        assert tasks[0].assignee is None
        assert report.assignees_dropped == 1


class TestDeadline:
    def test_accepts_date_named_in_quote(self):
        assert verify_deadline(
            "до 12 января",
            "Ещё нужен нагрузочный тест стенда до 12 января",
            "Прогнать нагрузочный тест стенда",
            None,
            "Ещё нужен нагрузочный тест стенда до 12 января",
        ) is True

    def test_rejects_date_missing_from_quote(self):
        assert verify_deadline(
            "в пятницу", "Аня подготовит макет", "Подготовить макет", "Аня", TZ_CONTROL
        ) is False

    def test_drops_deadline_that_belongs_to_milestone(self):
        transcript = "[00:01] Мария: Релиз переносим на 15 января. Игорь обновит документацию."
        tasks, _ = ground_tasks(
            [task("Обновить документацию", "Игорь", "15 января", "Игорь обновит документацию")],
            transcript,
        )
        assert tasks[0].deadline is None

    def test_keeps_deadline_equal_to_release_date_if_named_near_task(self):
        transcript = "[00:01] Мария: Релиз переносим на 15 января. Игорь обновит документацию к 15 января."
        tasks, _ = ground_tasks(
            [task("Обновить документацию", "Игорь", "к 15 января", "Игорь обновит документацию к 15 января")],
            transcript,
        )
        assert tasks[0].deadline == "к 15 января"

    def test_milestone_quote_without_task_clause(self):
        transcript = "Релиз 15 января. Мария подготовит сценарий онбординга."
        tasks, _ = ground_tasks(
            [task("Подготовить сценарий онбординга", "Мария", "15 января", "Релиз 15 января")],
            transcript,
        )
        assert tasks[0].deadline is None

    def test_date_named_for_task_elsewhere_is_kept(self):
        transcript = "Релиз 15 января. Мария подготовит сценарий к 15 января."
        tasks, _ = ground_tasks(
            [task("Подготовить сценарий", "Мария", "к 15 января", "Мария подготовит сценарий к 15 января")],
            transcript,
        )
        assert tasks[0].deadline == "к 15 января"


class TestInventedTasks:
    def test_drops_task_absent_from_transcript(self):
        tasks, report = ground_tasks(
            [task("Провести нагрузочный тест", "Игорь", None, "Проведём нагрузочный тест в четверг")],
            "Аня подготовит макет, Борис проверит форму.",
        )
        assert tasks == []
        assert report.tasks_dropped == 1
        assert report.dropped_task_titles == ["Провести нагрузочный тест"]

    def test_drops_real_quote_with_invented_title(self):
        transcript = "Релиз 15 января. Мария подготовит сценарий онбординга."
        tasks, report = ground_tasks(
            [task("Провести нагрузочный тест стенда", "Мария", None, "Мария подготовит сценарий онбординга")],
            transcript,
        )
        assert tasks == []
        assert report.tasks_dropped == 1

    def test_keeps_task_without_assignee_and_deadline(self):
        tasks, _ = ground_tasks(
            [task("Собрать список открытых вопросов для клиента", None, None,
                  "И давайте соберём список открытых вопросов для клиента")],
            "И давайте соберём список открытых вопросов для клиента.",
        )
        assert [t.as_dict() for t in tasks] == [
            {"title": "Собрать список открытых вопросов для клиента", "assignee": None, "deadline": None}
        ]

    def test_empty_fields_do_not_crash(self):
        tasks, report = ground_tasks(
            [task("", None, None, ""), task("Подготовить макет", "", "", "Аня подготовит макет")],
            TZ_CONTROL,
        )
        assert len(tasks) == 1
        assert tasks[0].assignee is None and tasks[0].deadline is None
        assert report.tasks_dropped == 1


class TestSpeakerLabelAssignee:
    def test_keeps_assignee_from_speaker_prefix_in_same_line(self):
        transcript = (
            "[02:58] Илья (бэкенд): Кода там немного. "
            "Я реализую новый график ретраев до среды, 16:00.\n"
            "[03:42] Марина: Русский и английский тексты писем я напишу сама."
        )
        tasks, report = ground_tasks(
            [
                task(
                    "Реализовать новый график ретраев",
                    "Илья",
                    "до среды, 16:00",
                    "Я реализую новый график ретраев до среды, 16:00.",
                ),
                task(
                    "Написать русский и английский тексты писем",
                    "Марина",
                    None,
                    "Русский и английский тексты писем я напишу сама.",
                ),
            ],
            transcript,
        )
        assert [(t.assignee, t.deadline) for t in tasks] == [
            ("Илья", "до среды, 16:00"),
            ("Марина", None),
        ]
        assert report.assignees_dropped == 0

    def test_does_not_leak_speaker_from_another_line(self):
        transcript = (
            "[02:58] Илья: Я закончил с логами.\n"
            "[03:20] Артём: Надо не забыть отключить старые правила алертов."
        )
        tasks, report = ground_tasks(
            [
                task(
                    "Отключить старые правила алертов",
                    "Илья",
                    None,
                    "Надо не забыть отключить старые правила алертов.",
                )
            ],
            transcript,
        )
        assert tasks[0].assignee is None
        assert report.assignees_dropped == 1
