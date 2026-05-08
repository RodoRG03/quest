import json
from OrdenSalida.models import EncabezadoOrdenSalida
from django.http import JsonResponse
from django.db import connection
from django.views.decorators.csrf import csrf_exempt

@csrf_exempt
def consulta_items_ebs(request):
    if request.method == 'POST':
        try:
            data = json.loads(request.body)
            ClavePlanta = data.get('ClavePlanta', "")
            Segment = data.get('Segment', "")
            PrimaryUnit = data.get('Primary_Unit', "")
            Description = data.get('Descripcion', "")
            folio = data.get('folio', None)

            tipo_orden = EncabezadoOrdenSalida.objects.get(folio=folio)
            Orden = tipo_orden.subtipo_orden.nombre.upper().strip() if tipo_orden.subtipo_orden and tipo_orden.subtipo_orden.nombre else 'None'

            with connection.cursor() as cursor:
                if Orden == "ACTIVO FIJO":
                    query = """
                        SELECT 
                            ISNULL(TRIM(UPPER(af.[ASSET_NUMBER])), '---') AS SEGMENT,  
                            ISNULL(TRIM(UPPER(af.[ASSET_DESCRIPTION])), '---') AS DESCRIPTION, 
                            ISNULL(TRIM(UPPER(af.[UNIT_OF_MEASURE])), '---') AS PRIMARY_UNIT_OF_MEASURE,
                            ISNULL(TRIM(UPPER(af.[NET_VALUE])), '---') AS NET_VALUE
                        FROM [SingleSignOnMcx].[dbo].[ActivosFijosEbs] af
                        WHERE 
                            (%s = '' OR af.[ASSET_NUMBER] LIKE '%%' + %s + '%%')
                            AND (%s = '' OR af.[ASSET_DESCRIPTION] LIKE '%%' + %s + '%%')
                            AND (%s = '' OR af.[UNIT_OF_MEASURE] LIKE '%%' + %s + '%%')
                            AND af.[PARENT_ASSET] IS NULL 
                            AND SUBSTRING(af.[LOCATION], 1, 3) IN ('RAZ', 'TEN', 'BHK', 'QCT', 'FDM', 'MCX', 'SCQ')
                            AND af.ASSET_ID IN (
                                SELECT ACT.Asset_Id 
                                FROM InversionesMaquinariaEquipos.dbo.Activos ACT 
                                WHERE ACT.IdActivoEstatus = 4
                            );
                    """
                    cursor.execute(query, [Segment, Segment, Description, Description, PrimaryUnit, PrimaryUnit])

                elif Orden == "INTERPLANTA" or Orden == "INTERPLANTAS":
                    query = """
                        SELECT 
                            ISNULL(TRIM(UPPER(af.[ASSET_NUMBER])), '---') AS SEGMENT,  
                            ISNULL(TRIM(UPPER(af.[ASSET_DESCRIPTION])), '---') AS DESCRIPTION, 
                            ISNULL(TRIM(UPPER(af.[UNIT_OF_MEASURE])), '---') AS PRIMARY_UNIT_OF_MEASURE,
                            ISNULL(TRIM(UPPER(af.[NET_VALUE])), '---') AS NET_VALUE
                        FROM [SingleSignOnMcx].[dbo].[ActivosFijosEbs] af
                        WHERE 
                            (%s = '' OR af.[ASSET_NUMBER] LIKE '%%' + %s + '%%')
                            AND (%s = '' OR af.[ASSET_DESCRIPTION] LIKE '%%' + %s + '%%')
                            AND (%s = '' OR af.[UNIT_OF_MEASURE] LIKE '%%' + %s + '%%')
                            AND af.[PARENT_ASSET] IS NULL 
                            AND SUBSTRING(af.[LOCATION], 1, 3) IN ('RAZ', 'TEN', 'BHK', 'QCT', 'FDM', 'MCX', 'SCQ')
                            AND af.ASSET_ID IN (
                                SELECT ACT.Asset_Id 
                                FROM InversionesMaquinariaEquipos.dbo.Activos ACT 
                                WHERE ACT.IdActivoEstatus = 4
                            )
                        UNION
                        SELECT 
                            TRIM(SEGMENT1) AS SEGMENT, 
                            TRIM(DESCRIPTION) AS DESCRIPTION, 
                            TRIM(PRIMARY_UNIT_OF_MEASURE) AS PRIMARY_UNIT_OF_MEASURE,
                            NULL AS NET_VALUE
                        FROM SingleSignOnMcx.dbo.ItemsEbs
                        WHERE TRIM(USER_ITEM_TYPE) <> 'PRODUCTO TERMINADO'
                            AND TRIM(ORG_NAME) = (
                                SELECT 
                                    CASE Planta 
                                        WHEN 'BLACK HAWK' THEN 'BLACKHAWK DE MEXICO'
                                        WHEN 'FORJA DE MONTERREY' THEN 'FORJA DE MONTERREY'
                                        WHEN 'RAMOS ARIZPE' THEN 'MACIMEX RAMOS ARIZPE'
                                        WHEN 'QUIMMCO CENTRO TECNOLÓGICO' THEN 'QUIMMCO CENTRO TECNOLOGICO'
                                        WHEN 'TENANGO DEL VALLE' THEN 'MACIMEX TENANGO DEL VALLE'
                                        ELSE 'Unknown'
                                    END
                                FROM SingleSignOnMcx.dbo.PlantasMcx 
                                WHERE TRIM(ClavePlanta) = TRIM(%s)
                            )
                            AND (%s = '' OR TRIM(UPPER(SEGMENT1)) LIKE UPPER('%%' + %s + '%%'))
                            AND (%s = '' OR TRIM(UPPER(PRIMARY_UNIT_OF_MEASURE)) LIKE UPPER('%%' + %s + '%%'))
                            AND (%s = '' OR TRIM(UPPER(DESCRIPTION)) LIKE UPPER('%%' + %s + '%%'));
                    """
                    cursor.execute(query, [
                        Segment, Segment, Description, Description, PrimaryUnit, PrimaryUnit,
                        ClavePlanta, Segment, Segment, PrimaryUnit, PrimaryUnit, Description, Description
                    ])

                else:
                    query = """
                        SELECT 
                            TRIM(SEGMENT1) AS SEGMENT1, 
                            TRIM(DESCRIPTION) AS DESCRIPTION, 
                            TRIM(PRIMARY_UNIT_OF_MEASURE) AS PRIMARY_UNIT_OF_MEASURE
                        FROM SingleSignOnMcx.dbo.ItemsEbs
                        WHERE TRIM(USER_ITEM_TYPE) <> 'PRODUCTO TERMINADO'
                            AND TRIM(ORG_NAME) = (
                                SELECT 
                                    CASE Planta 
                                        WHEN 'BLACK HAWK' THEN 'BLACKHAWK DE MEXICO'
                                        WHEN 'FORJA DE MONTERREY' THEN 'FORJA DE MONTERREY'
                                        WHEN 'RAMOS ARIZPE' THEN 'MACIMEX RAMOS ARIZPE'
                                        WHEN 'QUIMMCO CENTRO TECNOLÓGICO' THEN 'QUIMMCO CENTRO TECNOLOGICO'
                                        WHEN 'TENANGO DEL VALLE' THEN 'MACIMEX TENANGO DEL VALLE'
                                        ELSE 'Unknown'
                                    END
                                FROM SingleSignOnMcx.dbo.PlantasMcx 
                                WHERE TRIM(ClavePlanta) = TRIM(%s)
                            )
                            AND (%s = '' OR TRIM(UPPER(SEGMENT1)) LIKE UPPER('%%' + %s + '%%'))
                            AND (%s = '' OR TRIM(UPPER(PRIMARY_UNIT_OF_MEASURE)) LIKE UPPER('%%' + %s + '%%'))
                            AND (%s = '' OR TRIM(UPPER(DESCRIPTION)) LIKE UPPER('%%' + %s + '%%'));
                    """
                    cursor.execute(query, [ClavePlanta, Segment, Segment, PrimaryUnit, PrimaryUnit, Description, Description])

                resultados = cursor.fetchall()

            if resultados:
                if Orden == "ACTIVO FIJO" or Orden == "INTERPLANTA":
                    respuesta = {
                        "Items": [{
                            "Segment": row[0].strip() if row[0] else "",
                            "Descripcion": row[1].strip() if row[1] else "",
                            "Primary_Unit": row[2].strip() if row[2] else "",
                            "Net_Value": row[3].strip() if row[3] else "" if Orden == "ACTIVO FIJO" else None
                        } for row in resultados]
                    }
                else:
                    respuesta = {
                        "Items": [{
                            "Segment": row[0].strip() if row[0] else "",
                            "Descripcion": row[1].strip() if row[1] else "",
                            "Primary_Unit": row[2].strip() if row[2] else ""
                        } for row in resultados]
                    }
                return JsonResponse({
                    "status": 200,
                    "message": "Success",
                    "data": respuesta
                })
            else:
                return JsonResponse({
                    "status": 404,
                    "message": "No se encontraron resultados",
                    "data": {}
                })

        except Exception as e:
            return JsonResponse({
                "status": 500,
                "message": "Error en el servicio",
                "data": {"error": str(e)}
            })

    else:
        return JsonResponse({
            "status": 400,
            "message": "Se esperaba una solicitud POST",
            "data": {}
        })
