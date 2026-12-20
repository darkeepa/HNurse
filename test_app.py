from starlette.testclient import TestClient
from app.main import app

def test_endpoints():
    client = TestClient(app)
    
    endpoints = [
        ("/", 200, "Сводная оперативная панель"),
        ("/inventory", 200, "Медикаменты и расходные материалы"),
        ("/inventory/pku", 200, "Журнал предметно-количественного учета"),
        ("/inventory/print", 200, "ВЕДОМОСТЬ ОСТАТКОВ"),
        ("/staff", 200, "Штатный состав отделения"),
        ("/schedule", 200, "График дежурств"),
        ("/schedule/print-t13?year=2026&month=10", 200, "ТАБЕЛЬ УЧЕТА РАБОЧЕГО ВРЕМЕНИ"),
        ("/wards", 200, "Коечный фонд и движение пациентов"),
        ("/wards/diet-report", 200, "ПОРЦИОННИК"),
        ("/sanitation", 200, "Санитарно-эпидемиологический режим"),
    ]

    for path, expected_status, text_snippet in endpoints:
        resp = client.get(path)
        print(f"Testing {path} -> Status: {resp.status_code}")
        assert resp.status_code == expected_status, f"Expected {expected_status}, got {resp.status_code} for {path}"
        assert text_snippet in resp.text, f"Snippet '{text_snippet}' not found in {path}"

    print("ALL ENDPOINT TESTS PASSED SUCCESSFULLY! 100% OK.")

if __name__ == "__main__":
    test_endpoints()
