from __future__ import annotations

from enum import IntEnum, auto
from dataclasses import dataclass, field
import random

import tcod

class Game:
    def __init__(self, root_console: tcod.console.Console):
        self.root_console = root_console

        self.tile_cursor_x = 0
        self.tile_cursor_y = 0
        self.mode = Mode.TRAVEL_TO
        self.selected_line = 0

        self.player_sack = Inventory([GoodStack(GOOD_PUERH_TEA, 1)])
        self.cities = generate_cities()

        self.current_city_i = 0
        self.player_gold = 100
        self.starting_gold = self.player_gold
        self.spending_per_month = 100

        self.current_year = 1111
        self.current_month = 1
        self.current_day = 1
        self.starting_year = self.current_year
        self.starting_month = self.current_month
        self.starting_day = self.current_day
        self.month_of_death = random.randint(1, 12)
        self.year_of_death = self.current_year + random.randint(5, 10)
        self.is_dead = False
        self.advance_months(random.randint(0, 11))


    def handle_events(self, event: tcod.event.Event):
        match event:
            case tcod.event.KeyDown(sym=tcod.event.KeySym.DOWN):
                self.selected_line += 1
                self.selected_line = self.selected_line % self.get_item_count_for_current_mode()
            case tcod.event.KeyDown(sym=tcod.event.KeySym.UP):
                self.selected_line -= 1
                self.selected_line = self.selected_line % self.get_item_count_for_current_mode()
            case tcod.event.KeyDown(sym=tcod.event.KeySym.RIGHT):
                self.mode = self.mode.next()
                self.selected_line = 0 
            case tcod.event.KeyDown(sym=tcod.event.KeySym.LEFT):
                self.mode = self.mode.prev()
                self.selected_line = 0 
            case tcod.event.KeyDown(sym=tcod.event.KeySym.RETURN):
                if self.selected_line < self.get_item_count_for_current_mode():
                    match self.mode:
                        case Mode.TRAVEL_TO:
                            if self.selected_line != self.current_city_i:
                                self.advance_months(distance_between_cities(self.get_current_city(), self.cities[self.selected_line]))
                                self.current_city_i = self.selected_line
                        case Mode.SACK:
                            good = self.player_sack.good_stacks[self.selected_line].good
                            good = self.player_sack.remove_good(good)
                            if good:
                                self.get_current_city().inventory.add_good(good)
                                self.player_gold += self.get_current_city_price_for_good(good)
                        case Mode.CITY:
                            good = self.cities[self.current_city_i].inventory.good_stacks[self.selected_line].good
                            price = self.get_current_city_price_for_good(good)
                            if self.player_gold >= price:
                                good = self.cities[self.current_city_i].inventory.remove_good(good)
                                if good:
                                    self.player_gold -= price
                                    self.player_sack.add_good(good)


    def frame(self):
        self.begin_printing()

        if not self.is_dead:
            self.print_line("Humble merchant, welcome to the trading terminal...")
            self.print_n()
            self.print_line(f"Today: {self.get_date_string()}", fg=(168,195,188))
            self.print_line(f"Current city: {CITIES[self.current_city_i]}")
            self.print_line(f"Gold: {self.player_gold}", fg=(255, 223, 0))
            self.print_n()
            self.print_line(f"You think you will die in the month of {MONTHS[self.month_of_death - 1]} of {self.year_of_death}...", fg=(250, 200, 200))
            self.print_n()
            if self.player_gold < 0:
                self.print_line("Careful! You are in debt.", fg=(250, 100, 100))
                self.print_line("If you travel with no provisions, you will die!", fg=(250, 100, 100))
                self.print_n()

            match self.mode:
                case Mode.TRAVEL_TO:
                    self.print_line("Travel to:", bg=(50, 50, 50))
                    self.print_n()
                    city_print_items = []
                    for city in self.cities:
                        city_print_items.append(f"{city.name} - {distance_between_cities(self.get_current_city(), city)} months")
                    self.print_items_with_selection(city_print_items, self.selected_line)
                case Mode.SACK:
                    self.print_line("Sell goods from sack:", bg=(50, 50, 50))
                    self.print_n()
                    self.print_items_with_selection(list(f"{good_stack.good.name} x{good_stack.count} ({self.get_current_city_price_for_good(good_stack.good)})" for good_stack in self.player_sack.good_stacks), self.selected_line)
                case Mode.CITY:
                    self.print_line("Buy goods from city:", bg=(50, 50, 50))
                    self.print_n()
                    self.print_items_with_selection(list(f"{good_stack.good.name} x{good_stack.count} ({self.get_current_city_price_for_good(good_stack.good)})" for good_stack in self.cities[self.current_city_i].inventory.good_stacks), self.selected_line)
                case Mode.GOODS:
                    self.print_line("Goods info:", bg=(50, 50, 50))
                    self.print_n()
                    self.print_items_with_selection(list(f"{good.name} - {good.price} gold" for good in GOODS), self.selected_line)
        else:
            self.print_segment("Humble merchant, humble merchant, you have ")
            self.print_segment("died", fg=(250, 100, 100))
            self.print_segment(".")
            self.print_n()
            self.print_n()

            self.print_segment("You died due to ")
            self.print_segment(self.death_reason, fg=(255, 100, 100))
            self.print_segment(".")
            self.print_n()
            self.print_n()

            self.print_line(f"You died in in the month of {MONTHS[self.current_month - 1]} of {self.year_of_death}.")
            if self.get_months_travelled() > 12:
                if self.get_months_travelled() % 12 > 0:
                    self.print_line(f"After travelling the desert for {self.get_months_travelled() // 12} years and {self.get_months_travelled() % 12} months.")
                else:
                    self.print_line(f"After travelling the desert for exactly {self.get_months_travelled() // 12} years.")
            else:
                self.print_line(f"After travelling the desert for {self.get_months_travelled()} months.")

            self.print_line("Here is what your life was worth:")
            self.print_n()

            self.print_segment("You made ")
            self.print_segment(f"{self.player_gold - self.starting_gold} gold", fg=(255, 223, 0))
            self.print_segment(".")
            self.print_n()

            self.print_segment("On the day of your death, you held ")
            self.print_segment(f"{self.player_gold} gold", fg=(255, 223, 0))
            self.print_segment(" in your palm.")
            self.print_n()
            self.print_n()

            self.print_line("Had you any offsprings, this money would go to their benefit.")
            self.print_line("Alas, this wealth is scattered to the wind - the wind of time.")
            self.print_n()

            self.print_line("It's time's wind's time to shine now.", fg=(168,195,188))

    def begin_printing(self):
        self.root_console.draw_frame(0, 0, self.root_console.width, self.root_console.height)
        self.root_console.print(0, 0, "Silk: A trading simulator", width=self.root_console.width, alignment=tcod.constants.CENTER)

        self.tile_cursor_x = 2
        self.tile_cursor_y = 2

    def print_line(self, text: str, fg: tuple[int, int, int] = (255, 255, 255), bg: tuple[int, int, int] = (0, 0, 0)):
        if self.tile_cursor_x > 2:
            self.tile_cursor_x = 2
            self.tile_cursor_y += 1
        self.root_console.print(self.tile_cursor_x, self.tile_cursor_y, text, fg=fg, bg=bg)
        self.tile_cursor_y += 1

    def print_segment(self, text: str, fg: tuple[int, int, int] = (255, 255, 255), bg: tuple[int, int, int] = (0, 0, 0)):
        self.root_console.print(self.tile_cursor_x, self.tile_cursor_y, text, fg=fg, bg=bg)
        self.tile_cursor_x += len(text)

    def print_n(self):
        self.tile_cursor_x = 2
        self.tile_cursor_y += 1

    def print_items_with_selection(self, items: list[str], selected: int):
        for i, item in enumerate(items):
            if i == selected:
                fg = (0, 0, 0)
                bg = (255, 255, 255)
            else:
                fg = (255, 255, 255)
                bg = (0, 0, 0)
            self.print_line(item, fg, bg)

    def get_item_count_for_current_mode(self):
        match self.mode:
            case Mode.TRAVEL_TO:
                item_count = len(self.cities)
            case Mode.SACK:
                item_count = len(self.player_sack.good_stacks)
            case Mode.CITY:
                item_count = len(self.cities[self.current_city_i].inventory.good_stacks)
            case Mode.GOODS:
                item_count = len(GOODS)
            case _:
                item_count = 0
        return item_count
    
    def get_current_city(self) -> City:
        return self.cities[self.current_city_i]
    
    def get_current_city_price_for_good(self, good: Good) -> int:
        return int(good.price * self.get_current_city().price_table.get_multiplier(good))

    def advance_months(self, months: int):
        self.current_month += months
        years = self.current_month // 12
        self.current_month -= years * 12
        self.current_year += years
        self.current_day = get_random_month_day(self.current_month, self.current_year)
        for city in self.cities:
            city.regen_inventory_and_prices()
        if self.current_year > self.year_of_death or (self.current_year == self.year_of_death and self.current_month >= self.month_of_death):
            self.is_dead = True
            self.death_reason = "natural causes"
        if self.player_gold < 0:
            self.is_dead = True
            self.death_reason = "attrition"
        self.player_gold -= months * self.spending_per_month

    def get_months_travelled(self):
        if self.current_year > self.starting_year:
            months = 12 - self.starting_month
            months += self.current_month
            months += (self.current_year - self.starting_year - 1) * 12
        else:
            months = self.current_month - self.starting_month
        return months

    def get_date_string(self):
        return f"{DAY_ORDINALS[self.current_day - 1]} of {MONTHS[self.current_month - 1]}, in the Year of Grace {self.current_year}"


class Mode(IntEnum):
    @staticmethod
    def _generate_next_value_(name, start, count, last_values):
        return count

    TRAVEL_TO = auto()
    SACK = auto()
    CITY = auto()
    GOODS = auto()
    COUNT = auto()

    def next(self):
        v = (self.value + 1) % Mode.COUNT
        return Mode(v)
    
    def prev(self):
        v = (self.value - 1) % Mode.COUNT
        return Mode(v)
    
@dataclass
class Good:
    name: str
    price: int

GOOD_LAPIS_LAZULI = Good("Lapis Lazuli", 10)
GOOD_RUBY = Good("Ruby", 10)
GOOD_TURQUOISE = Good("Turquoise", 15)
GOOD_PARCHMENT = Good("Parchment", 5)
GOOD_PUERH_TEA = Good("Pu'erh Tea", 5)
GOOD_GOLDEN_PEACH = Good("Golden Peach", 3)
GOOD_DATE = Good("Date", 3)
GOOD_AMBER = Good("Amber", 5)
GOOD_HONEY = Good("Honey", 2)
GOOD_FUR = Good("Fur", 10)

GOODS = [
    GOOD_LAPIS_LAZULI,
    GOOD_RUBY,
    GOOD_TURQUOISE,
    GOOD_PARCHMENT,
    GOOD_PUERH_TEA,
    GOOD_GOLDEN_PEACH,
    GOOD_DATE,
    GOOD_AMBER,
    GOOD_HONEY,
    GOOD_FUR,
]

@dataclass
class GoodStack:
    good: Good
    count: int

@dataclass
class Inventory:
    good_stacks: list[GoodStack] = field(default_factory=list)

    def get_stack(self, good: Good) -> GoodStack | None:
        for stack in self.good_stacks:
            if stack.good == good:
                return stack
        return None
    
    def add_good(self, good: Good) -> None:
        stack = self.get_stack(good)
        if stack:
            stack.count += 1
        else:
            self.good_stacks.append(GoodStack(good, 1))

    def remove_good(self, good) -> Good | None:
        stack = self.get_stack(good)
        returned_good = None
        if stack:
            if stack.count > 0:
                stack.count -= 1
                returned_good = stack.good
            if stack.count <= 0:
                self.good_stacks.remove(stack)
        return returned_good

@dataclass
class PriceTable:
    entries: list[tuple[Good, float]] = field(default_factory=list)

    def add_entry(self, good: Good, multiplier: float):
        self.entries.append((good, multiplier))

    def get_multiplier(self, good: Good) -> float:
        for entry in self.entries:
            if entry[0] == good:
                return entry[1]
        return 1.0

@dataclass
class City:
    name: str
    location: tuple[int, int]
    inventory: Inventory = field(default_factory=Inventory)
    price_table: PriceTable = field(default_factory=PriceTable)

    def __init__(self, name: str, location: tuple[int, int]):
        self.name = name
        self.location = location
        self.regen_inventory_and_prices()

    def regen_inventory_and_prices(self):
        self.inventory = Inventory()
        for _ in range(10):
            good_i = random.randint(0, len(GOODS) - 1)
            self.inventory.add_good(GOODS[good_i])

        self.price_table = PriceTable()
        for good in GOODS:
            self.price_table.add_entry(good, random.choice(PRICE_MULTIPLIERS))

CITIES = ["Artcab", "Ecinev", "Dadhgab", "Gnauhnud", "Dnakramas"]
CITY_LOCATIONS = [(0, 0), (-10, 0), (-5, 0), (10, 0), (0, 3)]


PRICE_MULTIPLIERS = [0.5, 1.0, 1.5, 2.0, 3.0]

def generate_cities() -> list[City]:
    cities: list[City] = []
    for i, city_name in enumerate(CITIES):
        cities.append(City(city_name, CITY_LOCATIONS[i]))
    return cities

def distance_between_cities(city_a: City, city_b: City) -> int:
    dist = abs(city_b.location[0] - city_a.location[0]) + abs(city_b.location[1] - city_a.location[1])
    return dist

MONTHS = [
    "Joust",
    "Fester",
    "Marsh",
    "Activity",
    "Maybe",
    "Dune",
    "Duty",
    "Locust",
    "Semblance",
    "Octopus",
    "Northember",
    "Decimal"
]

MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]

DAY_ORDINALS = [
    '1st', '2nd', '3rd', '4th', '5th', '6th', '7th', '8th', '9th', '10th',
    '11th', '12th', '13th', '14th', '15th', '16th', '17th', '18th', '19th',
    '20th', '21st', '22nd', '23rd', '24th', '25th', '26th', '27th', '28th',
    '29th', '30th', '31st'
]

def get_random_month_day(month, year):
    is_leap = (year % 4 == 0 and (year % 100 != 0 or year % 400 == 0))
    max_days = MONTH_DAYS[month - 1] if month != 2 or not is_leap else 29
    return random.randint(1, max_days)
