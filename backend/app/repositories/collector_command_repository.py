
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.collector_command import CollectorCommand


class CollectorCommandRepository:

    def __init__(self, db: Session):
        self.db = db

    def get_by_id(self, command_id: int):
        return self.db.get(CollectorCommand, command_id)

    def get_by_id_for_collector(
        self,
        command_id: int,
        collector_id: int,
    ):
        statement = select(CollectorCommand).where(
            CollectorCommand.id == command_id,
            CollectorCommand.collector_id == collector_id,
        )

        return self.db.execute(statement).scalar_one_or_none()

    def get_all_by_collector(self, collector_id: int):
        statement = (
            select(CollectorCommand)
            .where(CollectorCommand.collector_id == collector_id)
            .order_by(CollectorCommand.created_at.desc())
        )

        return self.db.execute(statement).scalars().all()

    def create(self, command: CollectorCommand):
        self.db.add(command)
        self.db.flush()
        self.db.refresh(command)

        return command

    def claim_pending(
        self,
        collector_id: int,
        limit: int = 10,
    ):
        """
        Réserve les commandes PENDING d'un collector.

        FOR UPDATE SKIP LOCKED permet d'éviter que
        deux transactions récupèrent les mêmes commandes.
        """

        statement = (
            select(CollectorCommand)
            .where(
                CollectorCommand.collector_id == collector_id,
                CollectorCommand.status == "PENDING",
            )
            .order_by(CollectorCommand.created_at.asc())
            .limit(limit)
            .with_for_update(skip_locked=True)
        )

        commands = self.db.execute(statement).scalars().all()

        now = datetime.now(timezone.utc)

        for command in commands:
            command.status = "PROCESSING"
            command.claimed_at = now

        self.db.flush()

        return commands

    def update_result(
        self,
        command: CollectorCommand,
        status: str,
        result: dict | None = None,
        error_message: str | None = None,
    ):
        command.status = status
        command.result = result
        command.error_message = error_message
        command.executed_at = datetime.now(timezone.utc)

        self.db.flush()
        self.db.refresh(command)

        return command
