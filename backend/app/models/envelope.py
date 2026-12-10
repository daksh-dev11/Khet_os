from app.models.common import ResponseEnvelope


def build_envelope(tx, data: dict) -> dict:
    return {
        "data": data,
        "gates": tx.session["gates"],
        "stage_updated_at": tx.stage_updated_at,
        "server_time": tx.session["updated_at"],
    }
