"""Central SQLAlchemy ORM model registry across all domain modules."""


def register_all_models() -> None:
    """Import every module's ORM models so Base.metadata has all FK targets."""
    import modules.assessment.infrastructure.models  # noqa: F401
    import modules.comment.infrastructure.models  # noqa: F401
    import modules.gamification.infrastructure.models  # noqa: F401
    import modules.hackathon.infrastructure.models  # noqa: F401
    import modules.homework.infrastructure.models  # noqa: F401
    import modules.identity.infrastructure.models  # noqa: F401
    import modules.learning.infrastructure.models  # noqa: F401
    import modules.pdf_import.infrastructure.models  # noqa: F401
    import modules.question_bank.infrastructure.models  # noqa: F401
