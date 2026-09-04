from flask import Flask, jsonify, request
from flask_cors import CORS
from dotenv import load_dotenv

from config.database import db, configurar_database
from model.dispositivo import Dispositivo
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

CORS(app)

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
        
        
@app.route(
    "/api/ubicaciones",
    methods=["POST"]
)
def obtener():

    datos = request.get_json(silent=True)

    if not datos:

        return jsonify({
            "ok": False,
            "mensaje": "No se recibieron datos JSON"
        }), 400

    # -----------------------------------------------------
    # DATOS RECIBIDOS
    # -----------------------------------------------------

    identificador = datos.get("identificador")

    latitud = datos.get("latitud")

    longitud = datos.get("longitud")

    velocidad = datos.get("velocidad")

    precision = datos.get("precision")


    # -----------------------------------------------------
    # VALIDAR IDENTIFICADOR
    # -----------------------------------------------------

    if not identificador:

        return jsonify({
            "ok": False,
            "mensaje": "identificador es obligatorio"
        }), 400


    # -----------------------------------------------------
    # BUSCAR DISPOSITIVO
    # -----------------------------------------------------

    dispositivo = (

        db.session.query(Dispositivo)

        .filter(
            Dispositivo.identificador == identificador
        )

        .first()
    )


    if dispositivo is None:

        return jsonify({
            "ok": False,
            "mensaje": "Dispositivo no registrado"
        }), 404


    # -----------------------------------------------------
    # VALIDAR DISPOSITIVO ACTIVO
    # -----------------------------------------------------

    if not dispositivo.activo:

        return jsonify({
            "ok": False,
            "mensaje": "El dispositivo está desactivado"
        }), 403


    # -----------------------------------------------------
    # VALIDAR AUTORIZACIÓN DE RASTREO
    # -----------------------------------------------------

    if not dispositivo.rastreo_activo:

        return jsonify({
            "ok": False,
            "mensaje": "El rastreo no está autorizado para este dispositivo"
        }), 403


    # -----------------------------------------------------
    # VALIDAR LATITUD
    # -----------------------------------------------------

    if latitud is None:

        return jsonify({
            "ok": False,
            "mensaje": "latitud es obligatoria"
        }), 400


    # -----------------------------------------------------
    # VALIDAR LONGITUD
    # -----------------------------------------------------

    if longitud is None:

        return jsonify({
            "ok": False,
            "mensaje": "longitud es obligatoria"
        }), 400


    # -----------------------------------------------------
    # CONVERTIR VALORES NUMÉRICOS
    # -----------------------------------------------------

    try:

        latitud = float(latitud)

        longitud = float(longitud)

        if velocidad is not None:

            velocidad = float(velocidad)

        if precision is not None:

            precision = float(precision)

    except (ValueError, TypeError):

        return jsonify({
            "ok": False,
            "mensaje": "Los valores numéricos no son válidos"
        }), 400


    # -----------------------------------------------------
    # CREAR UBICACIÓN
    # -----------------------------------------------------

    nueva_ubicacion = Ubicacion(

        dispositivo_id=dispositivo.id,

        latitud=latitud,

        longitud=longitud,

        velocidad=velocidad,

        precision_gps=precision

    )


    # -----------------------------------------------------
    # GUARDAR UBICACIÓN
    # -----------------------------------------------------

    try:

        db.session.add(nueva_ubicacion)

        # Actualizar información del dispositivo
        dispositivo.ultima_comunicacion = db.func.now()

        dispositivo.ultima_ubicacion = db.func.now()

        dispositivo.gps_activo = True

        db.session.commit()


        return jsonify({

            "ok": True,

            "mensaje": "Ubicación guardada correctamente",

            "id": nueva_ubicacion.id,

            "dispositivo": {

                "id": dispositivo.id,

                "nombre": dispositivo.nombre,

                "identificador": dispositivo.identificador

            }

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
    "/api/ubicaciones/<string:identificador>/ultima",
    methods=["GET"]
)
def obtener_ultima_ubicacion(identificador):

    try:

        # -------------------------------------------------
        # BUSCAR DISPOSITIVO
        # -------------------------------------------------

        dispositivo = (

            db.session.query(Dispositivo)

            .filter(
                Dispositivo.identificador == identificador
            )

            .first()
        )


        if dispositivo is None:

            return jsonify({

                "ok": False,

                "mensaje": "Dispositivo no encontrado"

            }), 404


        # -------------------------------------------------
        # BUSCAR ÚLTIMA UBICACIÓN
        # -------------------------------------------------

        ubicacion = (

            db.session.query(Ubicacion)

            .filter(

                Ubicacion.dispositivo_id
                == dispositivo.id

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


        # -------------------------------------------------
        # RESPUESTA
        # -------------------------------------------------

        return jsonify({

            "ok": True,

            "dispositivo": {

                "id": dispositivo.id,

                "nombre": dispositivo.nombre,

                "identificador": dispositivo.identificador,

                "rastreo_activo": dispositivo.rastreo_activo,

                "gps_activo": dispositivo.gps_activo,

                "activo": dispositivo.activo

            },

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
        
@app.route(
    "/api/ubicaciones/<string:identificador>",
    methods=["GET"]
)
def obtener_historial(identificador):

    try:

        # -------------------------------------------------
        # LÍMITE DE REGISTROS
        # -------------------------------------------------

        limite = request.args.get(
            "limite",
            default=100,
            type=int
        )


        if limite < 1:

            limite = 1


        if limite > 1000:

            limite = 1000


        # -------------------------------------------------
        # BUSCAR DISPOSITIVO
        # -------------------------------------------------

        dispositivo = (

            db.session.query(Dispositivo)

            .filter(

                Dispositivo.identificador
                == identificador

            )

            .first()
        )


        if dispositivo is None:

            return jsonify({

                "ok": False,

                "mensaje": "Dispositivo no encontrado"

            }), 404


        # -------------------------------------------------
        # CONSULTAR HISTORIAL
        # -------------------------------------------------

        ubicaciones = (

            db.session.query(Ubicacion)

            .filter(

                Ubicacion.dispositivo_id
                == dispositivo.id

            )

            .order_by(

                Ubicacion.fecha_hora.desc()

            )

            .limit(limite)

            .all()
        )


        # -------------------------------------------------
        # CONSTRUIR RESULTADO
        # -------------------------------------------------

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


        # -------------------------------------------------
        # RESPUESTA
        # -------------------------------------------------

        return jsonify({

            "ok": True,

            "dispositivo": {

                "id": dispositivo.id,

                "nombre": dispositivo.nombre,

                "identificador": dispositivo.identificador

            },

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
        
@app.route(
    "/api/dispositivos/<string:identificador>",
    methods=["GET"]
)
def obtener_dispositivo(identificador):

    try:

        dispositivo = (

            db.session.query(Dispositivo)

            .filter(
                Dispositivo.identificador == identificador
            )

            .first()
        )

        if dispositivo is None:

            return jsonify({
                "ok": False,
                "mensaje": "Dispositivo no encontrado"
            }), 404

        return jsonify({

            "ok": True,

            "dispositivo": {

                "id": dispositivo.id,

                "nombre": dispositivo.nombre,

                "identificador": dispositivo.identificador,

                "rastreo_activo": dispositivo.rastreo_activo,

                "gps_activo": dispositivo.gps_activo,

                "activo": dispositivo.activo,

                "ultima_comunicacion": (
                    dispositivo.ultima_comunicacion.isoformat()
                    if dispositivo.ultima_comunicacion
                    else None
                ),

                "ultima_ubicacion": (
                    dispositivo.ultima_ubicacion.isoformat()
                    if dispositivo.ultima_ubicacion
                    else None
                ),

                "creado_en": (
                    dispositivo.creado_en.isoformat()
                    if dispositivo.creado_en
                    else None
                ),

                "actualizado_en": (
                    dispositivo.actualizado_en.isoformat()
                    if dispositivo.actualizado_en
                    else None
                )
            }

        }), 200

    except Exception as error:

        print(
            f"ERROR OBTENIENDO DISPOSITIVO: {error}"
        )

        return jsonify({
            "ok": False,
            "mensaje": "Error consultando dispositivo"
        }), 500
        
@app.route(
    "/api/dispositivos/<string:identificador>/rastreo",
    methods=["PUT"]
)
def cambiar_rastreo(identificador):

    datos = request.get_json(silent=True)

    if not datos:

        return jsonify({
            "ok": False,
            "mensaje": "No se recibieron datos JSON"
        }), 400


    # -----------------------------------------------------
    # OBTENER ESTADO
    # -----------------------------------------------------

    rastreo_activo = datos.get("rastreo_activo")


    # -----------------------------------------------------
    # VALIDAR ESTADO
    # -----------------------------------------------------

    if not isinstance(rastreo_activo, bool):

        return jsonify({
            "ok": False,
            "mensaje": "rastreo_activo debe ser true o false"
        }), 400


    try:

        # -------------------------------------------------
        # BUSCAR DISPOSITIVO
        # -------------------------------------------------

        dispositivo = (

            db.session.query(Dispositivo)

            .filter(
                Dispositivo.identificador == identificador
            )

            .first()
        )


        if dispositivo is None:

            return jsonify({
                "ok": False,
                "mensaje": "Dispositivo no encontrado"
            }), 404


        # -------------------------------------------------
        # VERIFICAR SI EL DISPOSITIVO ESTÁ ACTIVO
        # -------------------------------------------------

        if not dispositivo.activo:

            return jsonify({
                "ok": False,
                "mensaje": "El dispositivo está desactivado"
            }), 403


        # -------------------------------------------------
        # ACTUALIZAR RASTREO
        # -------------------------------------------------

        dispositivo.rastreo_activo = rastreo_activo


        # Si se detiene el rastreo,
        # indicamos que el GPS ya no está siendo utilizado
        if not rastreo_activo:

            dispositivo.gps_activo = False


        db.session.commit()


        # -------------------------------------------------
        # RESPUESTA
        # -------------------------------------------------

        return jsonify({

            "ok": True,

            "mensaje": (
                "Rastreo iniciado"
                if rastreo_activo
                else "Rastreo detenido"
            ),

            "dispositivo": {

                "id": dispositivo.id,

                "nombre": dispositivo.nombre,

                "identificador": dispositivo.identificador,

                "rastreo_activo": dispositivo.rastreo_activo,

                "gps_activo": dispositivo.gps_activo,

                "activo": dispositivo.activo

            }

        }), 200


    except Exception as error:

        db.session.rollback()

        print(
            f"ERROR CAMBIANDO ESTADO DE RASTREO: {error}"
        )

        return jsonify({

            "ok": False,

            "mensaje": "Error actualizando estado de rastreo"

        }), 500                        

# =========================================================
# INICIAR APLICACIÓN
# =========================================================

if __name__ == "__main__":

    app.run(
        host="0.0.0.0",
        port=5000
    )