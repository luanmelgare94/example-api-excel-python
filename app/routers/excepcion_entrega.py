from fastapi import APIRouter, File, UploadFile, HTTPException, Response
import io
import pandas as pd

# Crear la instancia del router
router = APIRouter(
    prefix="/excepcion_entrega",
    tags=["Automatizacion de excepcion de entrega"]
)

@router.post("/concatenar/", summary="Extraer números de seguimiento formateados con coma")
async def extraer_seguimiento(file: UploadFile = File(...)):
    # 1. Validar extensión de archivo
    if not (file.filename.endswith(".xlsx") or file.filename.endswith(".xls")):
        raise HTTPException(status_code=400, detail="El archivo debe tener formato .xlsx o .xls")

    try:
        contents = await file.read()
        
        # 2. Leer el Excel detectando la fila donde está la cabecera 'NUMEROSEGUIMIENTO'
        df_raw = pd.read_excel(io.BytesIO(contents), header=None)

        header_row = None
        for idx, row in df_raw.iterrows():
            # Limpiar valores: quitar espacios, convertir a mayúsculas
            row_values = [
                str(val).replace(" ", "").upper() 
                for val in row.values if pd.notnull(val)
            ]
            if "NUMEROSEGUIMIENTO" in row_values:
                header_row = idx
                break

        if header_row is None:
            raise HTTPException(
                status_code=400, 
                detail="No se encontró la columna 'NUMEROSEGUIMIENTO' en el archivo."
            )

        # 3. Leer el DataFrame con la cabecera correcta
        df = pd.read_excel(io.BytesIO(contents), header=header_row)
        
        # Normalizar los nombres de las columnas en el dataframe (eliminar espacios y guiones)
        df.columns = df.columns.astype(str).str.strip().str.replace(" ", "").str.upper()

        if "NUMEROSEGUIMIENTO" not in df.columns:
            raise HTTPException(
                status_code=400, 
                detail="La columna 'NUMEROSEGUIMIENTO' no está disponible en las cabeceras."
            )

        # 4. Extraer la serie, eliminar valores nulos/vacíos y limpiar espacios
        serie_seguimiento = df["NUMEROSEGUIMIENTO"].dropna().astype(str).str.strip()
        
        # Filtrar valores vacíos o cadenas no válidas ("nan", "")
        serie_seguimiento = serie_seguimiento[
            (serie_seguimiento != "") & (serie_seguimiento.str.lower() != "nan")
        ]

        if serie_seguimiento.empty:
            raise HTTPException(
                status_code=400, 
                detail="La columna 'NUMEROSEGUIMIENTO' se encuentra vacía."
            )

        # 5. Formatear cada registro añadiendo la coma al final y saltos de línea
        lineas_formateadas = [f"{num}," for num in serie_seguimiento]
        resultado_texto = "\n".join(lineas_formateadas)

        # 6. Devolver como texto plano (text/plain)
        return Response(
            content=resultado_texto,
            media_type="text/plain; charset=utf-8",
            headers={
                "Content-Disposition": 'inline; filename="seguimientos_extraidos.txt"'
            }
        )

    except HTTPException as he:
        raise he
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Error al procesar el archivo: {str(e)}")