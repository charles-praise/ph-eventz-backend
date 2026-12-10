from fastapi import APIRouter

from app.pages.misc import views

router = APIRouter(prefix="/api", tags=["misc"])

router.add_api_route("/notifications", views.list_notifications, methods=["GET"],
                     response_model=list[views.NotifOut])
router.add_api_route("/notifications/{notif_id}/read", views.mark_read,
                     methods=["PATCH"])
router.add_api_route("/notifications/read-all", views.mark_all_read,
                     methods=["POST"])
router.add_api_route("/safety-reports", views.list_reports, methods=["GET"],
                     response_model=list[views.SafetyOut])
router.add_api_route("/safety-reports", views.create_report, methods=["POST"],
                     response_model=views.SafetyOut, status_code=201)

admin_router = APIRouter(prefix="/api/admin", tags=["admin"])
admin_router.add_api_route("/stats", views.stats, methods=["GET"],
                           response_model=views.StatsOut)
admin_router.add_api_route("/profile/{user_id}/status", views.set_user_status,
                           methods=["PATCH"])
admin_router.add_api_route("/profile/{user_id}/role", views.set_user_role,
                           methods=["PATCH"])
admin_router.add_api_route("/events/{event_id}/status", views.set_event_status,
                           methods=["PATCH"])
admin_router.add_api_route("/settings/commission", views.set_commission,
                           methods=["PATCH"])

routers = [router, admin_router]