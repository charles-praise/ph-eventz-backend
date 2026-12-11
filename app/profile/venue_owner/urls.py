from fastapi import APIRouter

from app.profile.vendors import schemas, views

router = APIRouter(prefix="/api/vendors", tags=["vendors"])

router.add_api_route("", views.list_vendors, methods=["GET"],
                     response_model=list[ schemas.VendorOut])
router.add_api_route("/applications", views.apply_vendor, methods=["POST"],
                     status_code=201)
router.add_api_route("/{vendor_id}/enquiries", views.send_enquiry,
                     methods=["POST"], status_code=201)