from flask import Flask, jsonify, request
from dotenv import load_dotenv

from config.database import db, configurar_database
from model.ubicacion import Ubicacion
from sqlalchemy import text


# =========================================================
# VARIABLES DE ENTORNO
# =========================================================

load_dotenv()


# =========================================================
# APLICACIÓN
# =========================================================

app = Flask(__name__)

configurar_database(app)


@app.route("/", methods=["GET"])
def index():
    try:

        with db.engine.connect() as conexion:

            resultado = conexion.execute(
                text("SELECT 1")
            )

            resultado.fetchone()

        return {
            "ok": True,
            "mensaje": "Conexión con Neon funcionando"
        }

    except Exception as error:

        print(f"ERROR DE CONEXIÓN: {error}")

        return {
            "ok": False,
            "mensaje": "Error de conexión"
        }, 500
        
        
@app.route("/api/ubicaciones", methods=["POST"])
def obtener():

    datos = request.get_json(silent=True)

    if not datos:

        return jsonify({
            "ok": False,
            "mensaje": "No se recibieron datos JSON"
        }), 400

    _dispositivo_id = datos.get("dispositivo_id")
    _latitud = datos.get("latitud")
    _longitud = datos.get("longitud")
    _velocidad = datos.get("velocidad")
    _precision = datos.get("precision")

    # -----------------------------------------------------
    # VALIDACIONES
    # -----------------------------------------------------

    if not _dispositivo_id:

        return jsonify({
            "ok": False,
            "mensaje": "dispositivo_id es obligatorio"
        }), 400

    if _latitud is None:

        return jsonify({
            "ok": False,
            "mensaje": "latitud es obligatoria"
        }), 400

    if _longitud is None:

        return jsonify({
            "ok": False,
            "mensaje": "longitud es obligatoria"
        }), 400

    try:

        _latitud = float(_latitud)
        _longitud = float(_longitud)

        if _velocidad is not None:
            _velocidad = float(_velocidad)

        if _precision is not None:
            _precision = float(_precision)

    except (ValueError, TypeError):

        return jsonify({
            "ok": False,
            "mensaje": "Los valores numéricos no son válidos"
        }), 400

    # -----------------------------------------------------
    # CREAR OBJETO ORM
    # -----------------------------------------------------

    nueva_ubicacion = Ubicacion(
        dispositivo_id =_dispositivo_id,
        latitud =_latitud,
        longitud =_longitud,
        velocidad =_velocidad,
        precision_gps =_precision
    )

    try:

        db.session.add(nueva_ubicacion)

        db.session.commit()

        return jsonify({
            "ok": True,
            "mensaje": "Ubicación guardada correctamente",
            "id": nueva_ubicacion.id
        }), 200

    except Exception as error:

        db.session.rollback()

        print(
            f"ERROR GUARDANDO UBICACIÓN: {error}"
        )

        return jsonify({
            "ok": False,
            "mensaje": "Error guardando ubicación"
        }), 500
        
@app.route(
    "/api/ubicaciones/<string:dispositivo_id>/ultima",
    methods=["GET"]
)
def obtener_ultima_ubicacion(dispositivo_id):

    try:

        ubicacion = (
            db.session.query(Ubicacion)
            .filter(
                Ubicacion.dispositivo_id == dispositivo_id
            )
            .order_by(
                Ubicacion.fecha_hora.desc()
            )
            .first()
        )

        if ubicacion is None:

            return jsonify({
                "ok": False,
                "mensaje": "No existen ubicaciones para este dispositivo"
            }), 404

        return jsonify({
            "ok": True,
            "ubicacion": {
                "id": ubicacion.id,
                "dispositivo_id": ubicacion.dispositivo_id,
                "latitud": ubicacion.latitud,
                "longitud": ubicacion.longitud,
                "velocidad": ubicacion.velocidad,
                "precision": ubicacion.precision_gps,
                "fecha_hora": (
                    ubicacion.fecha_hora.isoformat()
                    if ubicacion.fecha_hora
                    else None
                )
            }
        }), 200

    except Exception as error:

        print(
            f"ERROR OBTENIENDO ÚLTIMA UBICACIÓN: {error}"
        )

        return jsonify({
            "ok": False,
            "mensaje": "Error consultando ubicación"
        }), 500


# =========================================================
# OBTENER HISTORIAL
# =========================================================

@app.route(
    "/api/ubicaciones/<string:dispositivo_id>",
    methods=["GET"]
)
def obtener_historial(dispositivo_id):

    try:

        # -------------------------------------------------
        # LÍMITE DE REGISTROS
        # -------------------------------------------------

        limite = request.args.get(
            "limite",
            default=100,
            type=int
        )

        # Evitar consultas demasiado grandes
        if limite < 1:
            limite = 1

        if limite > 1000:
            limite = 1000

        # -------------------------------------------------
        # CONSULTAR
        # -------------------------------------------------

        ubicaciones = (
            db.session.query(Ubicacion)
            .filter(
                Ubicacion.dispositivo_id == dispositivo_id
            )
            .order_by(
                Ubicacion.fecha_hora.desc()
            )
            .limit(limite)
            .all()
        )

        resultado = []

        for ubicacion in ubicaciones:

            resultado.append({
                "id": ubicacion.id,
                "dispositivo_id": ubicacion.dispositivo_id,
                "latitud": ubicacion.latitud,
                "longitud": ubicacion.longitud,
                "velocidad": ubicacion.velocidad,
                "precision": ubicacion.precision_gps,
                "fecha_hora": (
                    ubicacion.fecha_hora.isoformat()
                    if ubicacion.fecha_hora
                    else None
                )
            })

        return jsonify({
            "ok": True,
            "cantidad": len(resultado),
            "ubicaciones": resultado
        }), 200

    except Exception as error:

        print(
            f"ERROR OBTENIENDO HISTORIAL: {error}"
        )

        return jsonify({
            "ok": False,
            "mensaje": "Error consultando historial"
        }), 500                



# =========================================================
# INICIAR APLICACIÓN
# =========================================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000
    )