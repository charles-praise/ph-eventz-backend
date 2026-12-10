from fastapi import APIRouter

from app.events.venues import views

router = APIRouter(prefix="/api/centers", tags=["centers"])

router.add_api_route("", views.list_centers, methods=["GET"],
                     response_model=list[views.CenterOut])
router.add_api_route("/mine", views.my_center, methods=["GET"],
                     response_model=views.CenterOut | None)
router.add_api_route("", views.register_center, methods=["POST"],
                     response_model=views.CenterOut, status_code=201)
router.add_api_route("/mine", views.update_my_center, methods=["PATCH"],
                     response_model=views.CenterOut)