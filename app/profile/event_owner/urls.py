from fastapi import APIRouter

from app.profile.event_owner import views

router = APIRouter(prefix="/api/event_owner", tags=["event_owner"])

# Settings
router.add_api_route("/settings", views.get_settings, methods=["GET"],
                     response_model=views.SettingsIn)
router.add_api_route("/settings", views.save_settings, methods=["PUT"],
                     response_model=views.SettingsIn)

# Payouts
router.add_api_route("/payouts", views.list_payouts, methods=["GET"],
                     response_model=list[views.PayoutOut])
router.add_api_route("/payouts", views.request_payout, methods=["POST"],
                     response_model=views.PayoutOut, status_code=201)

# Check-in
router.add_api_route("/checkins", views.check_in, methods=["POST"],
                     response_model=views.CheckInOut)
router.add_api_route("/checkins/count", views.checkin_count, methods=["GET"])

# Artist
router.add_api_route("/artist", views.get_artist, methods=["GET"],
                     response_model=views.ArtistIn)
router.add_api_route("/artist", views.save_artist, methods=["PUT"],
                     response_model=views.ArtistIn)

# Livestreams
router.add_api_route("/livestreams", views.list_streams, methods=["GET"],
                     response_model=list[views.StreamOut])
router.add_api_route("/livestreams", views.add_stream, methods=["POST"],
                     response_model=views.StreamOut, status_code=201)
router.add_api_route("/livestreams/{stream_id}", views.delete_stream,
                     methods=["DELETE"], status_code=204)

# Sponsorships
router.add_api_route("/sponsorships", views.list_sponsorships, methods=["GET"],
                     response_model=list[views.SponsorOut])
router.add_api_route("/sponsorships", views.create_sponsorship, methods=["POST"],
                     response_model=views.SponsorOut, status_code=201)

# Affiliate
router.add_api_route("/affiliate", views.list_affiliate, methods=["GET"],
                     response_model=list[views.AffiliateOut])
router.add_api_route("/affiliate", views.create_affiliate, methods=["POST"],
                     response_model=views.AffiliateOut, status_code=201)