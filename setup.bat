@echo off
echo =========================================
echo PriceIQ - ML-Powered E-commerce Setup
echo =========================================
echo.

REM Install dependencies
echo Installing dependencies...
pip install -r requirements.txt

REM Run migrations
echo.
echo Running database migrations...
python manage.py makemigrations
python manage.py migrate

REM Import products
echo.
echo Importing product data...
python manage.py import_products synthetic_ecommerce_pricing_dataset.csv

REM Create superuser
echo.
set /p create_admin="Create admin user? (y/n): "
if /i "%create_admin%"=="y" (
    python manage.py createsuperuser
)

echo.
echo Setup complete!
echo.
echo To start the development server, run:
echo   python manage.py runserver
echo.
echo Then visit http://127.0.0.1:8000/ in your browser
echo.
pause
