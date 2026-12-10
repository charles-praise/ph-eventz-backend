from fastapi import APIRouter

from app.events import views

router = APIRouter(prefix="/api/events", tags=["events"])

router.add_api_route("", views.list_events, methods=["GET"],
                     response_model=list[views.EventOut])
router.add_api_route("/{event_id}", views.get_event, methods=["GET"],
                     response_model=views.EventOut)
router.add_api_route("/{event_id}/tickets", views.list_ticket_types,
                     methods=["GET"], response_model=list[views.TicketTypeOut])
router.add_api_route("/mine/list", views.my_events, methods=["GET"],
                     response_model=list[views.EventOut])
router.add_api_route("", views.create_event, methods=["POST"],
                     response_model=views.EventOut, status_code=201)
router.add_api_route("/{event_id}", views.delete_event, methods=["DELETE"],
                     status_code=204)
router.add_api_route("/{event_id}/tickets", views.create_ticket_type,
                     methods=["POST"], response_model=views.TicketTypeOut,
                     status_code=201)


# Favourites & purchase live on sibling routers
fav_router = APIRouter(prefix="/api/favourites", tags=["favourites"])
fav_router.add_api_route("", views.list_all_favourites, methods=["GET"],
                         response_model=list[views.FavouriteRow])
fav_router.add_api_route("/{event_id}/toggle", views.toggle_favourite,
                         methods=["POST"], response_model=views.ToggleOut)

ticket_router = APIRouter(prefix="/api/tickets", tags=["tickets"])
ticket_router.add_api_route("/purchase", views.purchase_ticket,
                            methods=["POST"], response_model=views.PurchaseOut)

routers = [router, fav_router, ticket_router]