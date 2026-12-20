import uvicorn

if __name__ == "__main__":
    print("=" * 65)
    print("  HNurse - АРМ Старшей медицинской сестры отделения")
    print("  Запуск локального сервера...")
    print("  Веб-интерфейс доступен по адресу: http://127.0.0.1:8000")
    print("  Интерактивная документация API:   http://127.0.0.1:8000/docs")
    print("=" * 65)
    uvicorn.run("app.main:app", host="127.0.0.1", port=8000, reload=True)
