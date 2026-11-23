"""Rules for windows (janelas): paging, and which classes /janelas/labels counts and under what names. The SQL is in
app.repositories.janela."""

from sqlalchemy.orm import Session

from app.models.janela import TARGETS, Janela
from app.repositories import janela as janela_repository
from app.schemas.janela import JanelaFilters, JanelaListParams, JanelaPage, RoadSummary
from app.services.errors import NotFoundError

# response key -> column it counts: first each target's model prediction, under <target>_pred, then its old rule
# label (02_sessoes) under the bare <target>; the response keeps this order
COUNTED_COLUMNS = {
    **{f"{target}_pred": f"{target}_pred" for target in TARGETS},
    **{target: f"{target}_label" for target in TARGETS},
}
# class name for the windows that have no value in the counted column (the old rules did not label every window)
UNLABELED = "unlabeled"


def list_janelas(db: Session, params: JanelaListParams) -> JanelaPage:
    """One page of the windows matching the filters, with how many match in all so the front end can page."""
    total = janela_repository.count_janelas(db, params)
    items = janela_repository.list_janelas(db, params, params.limit, params.offset)
    return JanelaPage(total=total, limit=params.limit, offset=params.offset, items=items)


def get_janela(db: Session, janela_key: str) -> Janela:
    """The whole window; raises NotFoundError if no window has that key."""
    janela = janela_repository.get_janela(db, janela_key)
    if janela is None:
        raise NotFoundError("Janela not found")
    return janela


def count_labels(db: Session, filters: JanelaFilters) -> dict[str, dict[str, int]]:
    """Per target, how many matching windows the model predicts in each class, and how many the old rules gave
    each label."""
    return {
        key: name_unlabeled(janela_repository.count_per_value(db, filters, column))
        for key, column in COUNTED_COLUMNS.items()
    }


def name_unlabeled(counts: dict[str | None, int]) -> dict[str, int]:
    """Counts the windows without a value (NULL) under the class UNLABELED."""
    return {(label if label is not None else UNLABELED): count for label, count in counts.items()}


def list_road_summaries(db: Session, filters: JanelaFilters) -> list[RoadSummary]:
    """Per road, totals of the matching windows, the most travelled road first."""
    return [RoadSummary(**road) for road in janela_repository.road_summaries(db, filters)]
