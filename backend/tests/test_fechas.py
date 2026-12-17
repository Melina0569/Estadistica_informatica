import unittest
from datetime import date

import pandas as pd

from routes.estudiantes import (
    _limpiar_dataframe,
    analizar_calidad_datos,
    convertir_fecha,
)


class ConvertirFechaTests(unittest.TestCase):
    def test_iso_string_keeps_month_and_day(self):
        self.assertEqual(convertir_fecha("2001-04-03"), date(2001, 4, 3))

    def test_ambiguous_slash_date_defaults_to_day_first(self):
        self.assertEqual(convertir_fecha("03/04/2001"), date(2001, 4, 3))

    def test_unambiguous_month_first_date_is_recovered(self):
        self.assertEqual(convertir_fecha("12/31/2001"), date(2001, 12, 31))

    def test_excel_datetime_value_is_preserved(self):
        self.assertEqual(
            convertir_fecha(pd.Timestamp("2001-04-03 15:30")),
            date(2001, 4, 3),
        )

    def test_invalid_date_is_reported_instead_of_discarded(self):
        value = "31/02/2001"
        report = analizar_calidad_datos(
            _limpiar_dataframe(
                pd.DataFrame({"Fecha de nacimiento": [value]})
            )
        )

        self.assertEqual(report["estado"], "NO_APTO")
        self.assertEqual(
            report["inconsistencias"][0]["campo"],
            "Fecha de nacimiento",
        )
        self.assertEqual(
            report["inconsistencias"][0]["fila_excel"],
            2,
        )


if __name__ == "__main__":
    unittest.main()
