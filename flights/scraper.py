from selenium import webdriver
from selenium.webdriver.common.by import By
from selenium.webdriver.support.ui import WebDriverWait
from selenium.webdriver.support import expected_conditions as EC
from django.conf import settings
from .models import Flight
import time
import re


class FlightScraper:
    BASE_URL = "https://ctb.business-class.com"
    TIMEOUT = 30

    def __init__(self):
        self.driver = None

    def _create_driver(self):
        options = webdriver.ChromeOptions()
        options.add_argument("--no-sandbox")
        options.add_argument("--disable-dev-shm-usage")
        options.add_argument("--disable-gpu")
        options.add_argument("--window-size=1920,1080")
        options.add_argument("--disable-blink-features=AutomationControlled")
        options.add_argument(
            "--user-agent=Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
        )

        self.driver = webdriver.Remote(
            command_executor=settings.SELENIUM_URL, options=options
        )

    def _close_driver(self):
        if self.driver:
            self.driver.quit()
            self.driver = None

    def _format_date(self, date_str):
        parts = date_str.split("/")
        return f"{parts[2]}-{parts[0].zfill(2)}-{parts[1].zfill(2)}"

    def _determine_trip_type(self, legs):
        if len(legs) == 1:
            return "one-way"
        if len(legs) == 2:
            if (
                legs[0]["origin"] == legs[1]["destination"]
                and legs[0]["destination"] == legs[1]["origin"]
            ):
                return "return"
        return "multi-city"

    def _build_url(self, legs, adt, cnn, inf, cabin):
        trip_type = self._determine_trip_type(legs)

        if trip_type == "one-way":
            route = f"{legs[0]['origin']}-{legs[0]['destination']}"
            date = self._format_date(legs[0]["date"])
            return f"{self.BASE_URL}/result/one-way/{route}/{date}/{cabin}/{adt}:{cnn}:{inf}"

        routes = ":".join([f"{leg['origin']}-{leg['destination']}" for leg in legs])
        dates = ":".join([self._format_date(leg["date"]) for leg in legs])
        cabins = ":".join([cabin] * len(legs))

        return f"{self.BASE_URL}/result/{trip_type}/{routes}/{dates}/{cabins}/{adt}:{cnn}:{inf}"

    def _scroll_page(self, times=3):
        for _ in range(times):
            self.driver.execute_script(
                "window.scrollTo(0, document.body.scrollHeight);"
            )
            time.sleep(2)

    def _parse_results(self, trip_type):
        results = []

        tickets = self.driver.find_elements(By.CSS_SELECTOR, "div.ticket")

        for ticket in tickets:
            try:
                price_el = ticket.find_element(By.CSS_SELECTOR, "span.price-item--usd")
                price_text = (
                    price_el.text.replace("$", "").replace(",", "").replace("\n", "")
                )
                price_match = re.search(r"(\d+\.?\d*)", price_text)
                price = float(price_match.group(1)) if price_match else 0

                if price == 0:
                    continue

                dep_time = ticket.find_element(
                    By.CSS_SELECTOR, ".ticket__flight-from .ticket__flight-time"
                ).text.strip()
                dep_airport = ticket.find_element(
                    By.CSS_SELECTOR, ".ticket__flight-from .ticket__flight-airport"
                ).text.strip()

                arr_time = ticket.find_element(
                    By.CSS_SELECTOR, ".ticket__flight-to .ticket__flight-time"
                ).text.strip()
                arr_airport = ticket.find_element(
                    By.CSS_SELECTOR, ".ticket__flight-to .ticket__flight-airport"
                ).text.strip()

                duration = ticket.find_element(
                    By.CSS_SELECTOR, ".ticket__flight-duration"
                ).text.strip()

                stops = ticket.find_element(
                    By.CSS_SELECTOR, ".ticket__flight-stops-tip"
                ).text.strip()

                airline = ""
                try:
                    toggle = ticket.find_element(By.CSS_SELECTOR, "a.ticket__more")
                    self.driver.execute_script("arguments[0].click();", toggle)
                    time.sleep(0.5)
                    airline_el = ticket.find_element(
                        By.CSS_SELECTOR, ".ticket-details-flight__airlines b"
                    )
                    airline = airline_el.text.strip()
                except:
                    pass

                results.append(
                    {
                        "airline": airline,
                        "price": price,
                        "departure_time": dep_time,
                        "departure_airport": dep_airport,
                        "arrival_time": arr_time,
                        "arrival_airport": arr_airport,
                        "duration": duration,
                        "stops": stops,
                        "trip_type": trip_type,
                    }
                )

            except Exception:
                continue

        return results

    def _save_to_db(self, results, legs):
        from datetime import datetime

        date_str = self._format_date(legs[0]["date"])
        flight_date = datetime.strptime(date_str, "%Y-%m-%d")

        for result in results:
            try:
                time_str = result["departure_time"].replace(" ", "")
                flight_datetime = datetime.strptime(
                    f"{date_str} {time_str}", "%Y-%m-%d %I:%M%p"
                )
            except:
                flight_datetime = flight_date

            Flight.objects.create(
                departure=result["departure_airport"],
                arrival=result["arrival_airport"],
                date=flight_datetime,
                price=result["price"],
                airline=result["airline"],
                trip_type=result["trip_type"],
            )

    def search(self, legs, passengers, cabin):
        try:
            self._create_driver()

            adt = passengers.get("ADT", "1")
            cnn = passengers.get("CNN", "0")
            inf = passengers.get("INF", "0")

            url = self._build_url(legs, adt, cnn, inf, cabin)
            trip_type = self._determine_trip_type(legs)

            self.driver.get(url)

            WebDriverWait(self.driver, self.TIMEOUT).until(
                EC.presence_of_element_located((By.CSS_SELECTOR, "div.ticket"))
            )

            time.sleep(5)
            self._scroll_page(3)

            results = self._parse_results(trip_type)

            self._save_to_db(results, legs)

            return {
                "url": url,
                "trip_type": trip_type,
                "count": len(results),
                "results": results,
            }

        except Exception as e:
            return {
                "error": str(e),
                "url": url if "url" in locals() else None,
                "trip_type": trip_type if "trip_type" in locals() else None,
            }
        finally:
            self._close_driver()
