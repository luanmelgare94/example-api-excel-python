from fastapi import APIRouter, File, UploadFile, HTTPException, Response
import io
import pandas as pd

# Crear la instancia del router
router = APIRouter(
    prefix="/excel",
    tags=["Procesamiento de Excel"]
)

@router.post("/procesar-excel/")
async def procesar_excel(file: UploadFile = File(...)):
    if not (file.filename.endswith(".xlsx") or file.filename.endswith(".xls")):
        raise HTTPException(status_code=400, detail="El archivo debe tener formato .xlsx o .xls")

    try:
        contents = await file.read()
        
        df_raw = pd.read_excel(io.BytesIO(contents), header=None)

        header_row = None
        for idx, row in df_raw.iterrows():
            row_values = [str(val).strip().upper() for val in row.values if pd.notnull(val)]
            if "ID" in row_values:
                header_row = idx
                break

        if header_row is None:
            raise HTTPException(status_code=400, detail="No se encontró la columna ID")

        df = pd.read_excel(io.BytesIO(contents), header=header_row)
        df = df.dropna(how="all", axis=1).dropna(how="all", axis=0)
        df.columns = df.columns.astype(str).str.strip().str.upper()

        # Unir nombres
        df["NOMBRES COMPLETOS"] = (
            df["NOMBRES"].fillna("").astype(str).str.strip() + " " +
            df["APELLIDO PATERNO"].fillna("").astype(str).str.strip() + " " +
            df["APELLIDO MATERNO"].fillna("").astype(str).str.strip()
        ).str.strip()

        # Calcular edad
        df["FECHA DE NACIMIENTO"] = pd.to_datetime(df["FECHA DE NACIMIENTO"], dayfirst=True, errors="coerce")
        hoy = pd.Timestamp.now()
        df["AÑOS"] = df["FECHA DE NACIMIENTO"].apply(
            lambda f: None if pd.isnull(f) else hoy.year - f.year - ((hoy.month, hoy.day) < (f.month, f.day))
        )

        df_resultado = df[["ID", "NOMBRES COMPLETOS", "AÑOS"]].copy()

        output = io.BytesIO()
        with pd.ExcelWriter(output, engine="openpyxl") as writer:
            df_resultado.to_excel(writer, sheet_name="Nuevos datos", index=False)
        
        excel_bytes = output.getvalue()

        return Response(
            content=excel_bytes,
            media_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            headers={
                "Content-Disposition": 'attachment; filename="Nuevos_datos.xlsx"'
            }
        )

    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))