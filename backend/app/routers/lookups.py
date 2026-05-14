from fastapi import APIRouter, Depends, HTTPException, Response, status
from sqlalchemy.orm import Session

from ..database import get_db
from ..dependencies import get_current_admin_user, get_current_user
from ..models import Actor, Country, Director, Genre, Language, User, Writer
from ..schemas import NameCreate, NameRead, NameUpdate


def build_lookup_router(prefix: str, model: type) -> APIRouter:
    router = APIRouter(prefix=f"/{prefix}", tags=[prefix])

    def get_item(db: Session, item_id: int):
        item = db.get(model, item_id)
        if item is None:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail=f"{prefix[:-1].title()} not found")
        return item

    @router.post("/", response_model=NameRead, status_code=status.HTTP_201_CREATED, name=f"create_{prefix}")
    def create_item(
        payload: NameCreate,
        db: Session = Depends(get_db),
        _: User = Depends(get_current_admin_user),
    ):
        if db.query(model).filter(model.name == payload.name).first() is not None:
            raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Name already exists")
        item = model(name=payload.name)
        db.add(item)
        db.commit()
        db.refresh(item)
        return item

    @router.get("/", response_model=list[NameRead], name=f"list_{prefix}")
    def list_items(
        skip: int = 0,
        limit: int = 100,
        db: Session = Depends(get_db),
        _: User = Depends(get_current_user),
    ):
        return db.query(model).offset(skip).limit(limit).all()

    @router.get("/{item_id}", response_model=NameRead, name=f"read_{prefix}")
    def read_item(
        item_id: int,
        db: Session = Depends(get_db),
        _: User = Depends(get_current_user),
    ):
        return get_item(db, item_id)

    @router.patch("/{item_id}", response_model=NameRead, name=f"update_{prefix}")
    def update_item(
        item_id: int,
        payload: NameUpdate,
        db: Session = Depends(get_db),
        _: User = Depends(get_current_admin_user),
    ):
        item = get_item(db, item_id)
        if payload.name is not None:
            existing = db.query(model).filter(model.name == payload.name, model.id != item_id).first()
            if existing is not None:
                raise HTTPException(status_code=status.HTTP_409_CONFLICT, detail="Name already exists")
            item.name = payload.name
        db.commit()
        db.refresh(item)
        return item

    @router.delete("/{item_id}", status_code=status.HTTP_204_NO_CONTENT, name=f"delete_{prefix}")
    def delete_item(
        item_id: int,
        db: Session = Depends(get_db),
        _: User = Depends(get_current_admin_user),
    ) -> Response:
        item = get_item(db, item_id)
        db.delete(item)
        db.commit()
        return Response(status_code=status.HTTP_204_NO_CONTENT)

    return router


lookup_routers: list[APIRouter] = [
    build_lookup_router("genres", Genre),
    build_lookup_router("directors", Director),
    build_lookup_router("writers", Writer),
    build_lookup_router("actors", Actor),
    build_lookup_router("languages", Language),
    build_lookup_router("countries", Country),
]
