"""Denser Americas (2026-11-15): candidate real modern cities for North and South America, projected with the
americas_spec.py projections, picked greedily by importance with a minimum spacing, written as a carve_regions spec.
usage: python americas_dense_spec.py [--min 14] [--out regions_americas_dense.json]
Entry: (key, settlement display, province display, lon, lat, importance 1-5, flags)
flags: c = castle, p = wants a port, H = huge city.  Levels: town 5 large_city (H huge_city), 4 city, 3 large_town,
2 town, 1 village; castle 5+4 large_city (citadel), 3 city (fortress), 2 large_town, 1 village.
"""
import os, re, sys, json, math
import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
src = open(os.path.join(HERE, "americas_spec.py"), encoding="utf-8").read()
ns = {}
exec(src.split("# name, province display")[0], ns)
na_p = ns["na"]     # standard (negative west) longitude, like sa
sa_p = ns["sa"]

NA = [
 # --- US Northeast / Mid-Atlantic
 ("Philadelphia", "Philadelphia", "Pennsylvania", -75.16, 39.95, 5, "pH"),
 ("Washington", "Washington", "Maryland", -77.04, 38.90, 5, ""),
 ("Boston", "Boston", "Massachusetts", -71.06, 42.36, 5, "p"),
 ("Pittsburgh", "Pittsburgh", "Allegheny", -80.00, 40.44, 4, "c"),
 ("Albany", "Albany", "Hudson Valley", -73.75, 42.65, 3, ""),
 ("Buffalo", "Buffalo", "Niagara", -78.88, 42.89, 3, ""),
 ("Hartford", "Hartford", "Connecticut", -72.68, 41.76, 2, ""),
 ("Portland_ME", "Portland", "Maine", -70.26, 43.66, 3, "p"),
 ("Bangor", "Bangor", "Penobscot", -68.77, 44.80, 2, ""),
 ("Burlington", "Burlington", "Vermont", -73.21, 44.48, 2, "c"),
 ("Norfolk", "Norfolk", "Tidewater", -76.29, 36.85, 3, "p"),
 ("Harrisburg", "Harrisburg", "Susquehanna", -76.88, 40.27, 2, ""),
 ("Scranton", "Scranton", "Poconos", -75.66, 41.41, 1, ""),
 ("Charleston_WV", "Charleston", "West Virginia", -81.63, 38.35, 2, "c"),
 ("Roanoke", "Roanoke", "Blue Ridge", -79.94, 37.27, 2, "c"),
 # --- US Southeast
 ("Raleigh", "Raleigh", "North Carolina", -78.64, 35.78, 3, ""),
 ("Charlotte", "Charlotte", "Piedmont", -80.84, 35.23, 4, ""),
 ("Wilmington", "Wilmington", "Cape Fear", -77.94, 34.23, 2, "p"),
 ("Charleston", "Charleston", "South Carolina", -79.93, 32.78, 4, "p"),
 ("Columbia", "Columbia", "Midlands", -81.03, 34.00, 2, ""),
 ("Savannah", "Savannah", "Georgia Coast", -81.10, 32.08, 3, "p"),
 ("Augusta", "Augusta", "Savannah River", -81.97, 33.47, 2, ""),
 ("Atlanta", "Atlanta", "Georgia", -84.39, 33.75, 5, ""),
 ("Macon", "Macon", "Ocmulgee", -83.63, 32.84, 2, ""),
 ("Jacksonville", "Jacksonville", "First Coast", -81.66, 30.33, 3, "p"),
 ("Tallahassee", "Tallahassee", "Apalachee", -84.28, 30.44, 2, ""),
 ("Tampa", "Tampa", "Tampa Bay", -82.46, 27.95, 4, "p"),
 ("Orlando", "Orlando", "Central Florida", -81.38, 28.54, 3, ""),
 ("Miami", "Miami", "Florida", -80.19, 25.76, 4, "p"),
 ("Pensacola", "Pensacola", "West Florida", -87.22, 30.42, 2, "p"),
 ("Knoxville", "Knoxville", "East Tennessee", -83.92, 35.96, 3, "c"),
 ("Asheville", "Asheville", "Smoky Mountains", -82.55, 35.60, 1, "c"),
 ("Nashville", "Nashville", "Tennessee", -86.78, 36.16, 4, ""),
 ("Chattanooga", "Chattanooga", "Cumberland", -85.31, 35.05, 2, ""),
 ("Memphis", "Memphis", "West Tennessee", -90.05, 35.15, 4, ""),
 ("Louisville", "Louisville", "Kentucky", -85.76, 38.25, 4, ""),
 ("Lexington", "Lexington", "Bluegrass", -84.50, 38.04, 2, "c"),
 ("Birmingham", "Birmingham", "Alabama", -86.80, 33.52, 3, ""),
 ("Montgomery", "Montgomery", "Alabama River", -86.30, 32.37, 2, ""),
 ("Mobile", "Mobile", "Gulf Coast", -88.04, 30.69, 3, "p"),
 ("Jackson", "Jackson", "Pearl River", -90.18, 32.30, 3, ""),
 ("New_Orleans", "New Orleans", "Louisiana", -90.07, 29.95, 5, "p"),
 ("Baton_Rouge", "Baton Rouge", "Acadiana", -91.15, 30.45, 2, ""),
 ("Shreveport", "Shreveport", "Red River Valley", -93.75, 32.52, 2, ""),
 ("Little_Rock", "Little Rock", "Arkansas", -92.29, 34.75, 3, ""),
 ("Fort_Smith", "Fort Smith", "Ozarks", -94.40, 35.39, 1, "c"),
 # --- US Midwest
 ("Chicago", "Chicago", "Illinois", -87.63, 41.88, 5, "H"),
 ("Detroit", "Detroit", "Michigan", -83.05, 42.33, 5, ""),
 ("Cleveland", "Cleveland", "Ohio", -81.69, 41.50, 4, ""),
 ("Columbus", "Columbus", "Central Ohio", -83.00, 39.96, 3, ""),
 ("Cincinnati", "Cincinnati", "Ohio Valley", -84.51, 39.10, 4, ""),
 ("Indianapolis", "Indianapolis", "Indiana", -86.16, 39.77, 4, ""),
 ("Fort_Wayne", "Fort Wayne", "Maumee", -85.14, 41.08, 2, "c"),
 ("Grand_Rapids", "Grand Rapids", "West Michigan", -85.67, 42.96, 2, ""),
 ("Lansing", "Lansing", "Mid-Michigan", -84.56, 42.73, 1, ""),
 ("Milwaukee", "Milwaukee", "Wisconsin", -87.90, 43.04, 4, ""),
 ("Green_Bay", "Green Bay", "Fox River", -88.02, 44.51, 2, ""),
 ("Springfield", "Springfield", "Central Illinois", -89.65, 39.80, 2, ""),
 ("Peoria", "Peoria", "Illinois Valley", -89.59, 40.69, 1, ""),
 ("Des_Moines", "Des Moines", "Iowa", -93.60, 41.59, 3, ""),
 ("Cedar_Rapids", "Cedar Rapids", "Eastern Iowa", -91.67, 41.98, 1, ""),
 ("Minneapolis", "Minneapolis", "Minnesota", -93.27, 44.98, 5, ""),
 ("Rochester_MN", "Rochester", "Southern Minnesota", -92.47, 44.02, 1, ""),
 ("Duluth", "Duluth", "Arrowhead", -92.10, 46.79, 2, "p"),
 ("Kansas_City", "Kansas City", "Missouri", -94.58, 39.10, 4, ""),
 ("Springfield_MO", "Springfield", "Ozark Plateau", -93.29, 37.21, 2, ""),
 ("Columbia_MO", "Columbia", "Boonslick", -92.33, 38.95, 1, ""),
 ("Omaha", "Omaha", "Nebraska", -95.94, 41.26, 3, ""),
 ("Lincoln", "Lincoln", "Salt Valley", -96.70, 40.81, 1, ""),
 ("Topeka", "Topeka", "Kansas", -95.69, 39.05, 2, ""),
 ("Sioux_Falls", "Sioux Falls", "South Dakota", -96.73, 43.55, 2, ""),
 ("Fargo", "Fargo", "North Dakota", -96.79, 46.88, 2, ""),
 ("Pierre", "Pierre", "Missouri Breaks", -100.35, 44.37, 1, ""),
 ("Rapid_City", "Rapid City", "Black Hills", -103.23, 44.08, 2, "c"),
 ("Minot", "Minot", "Souris", -101.30, 48.23, 1, ""),
 ("North_Platte", "North Platte", "Sandhills", -100.77, 41.12, 1, ""),
 ("Dodge_City", "Dodge City", "High Plains", -100.02, 37.75, 1, "c"),
 # --- Texas / Plains
 ("Houston", "Houston", "Texas", -95.37, 29.76, 5, "pH"),
 ("Dallas", "Dallas", "North Texas", -96.80, 32.78, 5, ""),
 ("San_Antonio", "San Antonio", "South Texas", -98.49, 29.42, 4, "c"),
 ("Austin", "Austin", "Hill Country", -97.74, 30.27, 3, ""),
 ("Waco", "Waco", "Brazos", -97.15, 31.55, 1, ""),
 ("Corpus_Christi", "Corpus Christi", "Coastal Bend", -97.40, 27.80, 2, "p"),
 ("Laredo", "Laredo", "Rio Grande", -99.50, 27.53, 2, "c"),
 ("El_Paso", "El Paso", "West Texas", -106.49, 31.76, 3, "c"),
 ("Lubbock", "Lubbock", "Llano Estacado", -101.85, 33.58, 2, ""),
 ("Amarillo", "Amarillo", "Panhandle", -101.83, 35.22, 2, ""),
 ("Midland", "Midland", "Permian Basin", -102.08, 31.99, 1, ""),
 ("San_Angelo", "San Angelo", "Edwards Plateau", -100.44, 31.46, 1, "c"),
 ("Abilene", "Abilene", "Big Country", -99.73, 32.45, 1, ""),
 ("Oklahoma_City", "Oklahoma City", "Oklahoma", -97.52, 35.47, 3, ""),
 ("Tulsa", "Tulsa", "Green Country", -95.99, 36.15, 3, ""),
 ("Wichita_Falls", "Wichita Falls", "Red River Plains", -98.49, 33.91, 1, ""),
 # --- West
 ("Denver", "Denver", "Colorado", -104.99, 39.74, 4, "c"),
 ("Colorado_Springs", "Colorado Springs", "Pikes Peak", -104.82, 38.83, 2, "c"),
 ("Pueblo", "Pueblo", "Arkansas Valley", -104.61, 38.25, 1, ""),
 ("Cheyenne", "Cheyenne", "Wyoming", -104.82, 41.14, 2, "c"),
 ("Casper", "Casper", "North Platte", -106.31, 42.85, 1, ""),
 ("Albuquerque", "Albuquerque", "New Mexico", -106.65, 35.08, 3, ""),
 ("Santa_Fe", "Santa Fe", "Rio Arriba", -105.94, 35.69, 2, "c"),
 ("Roswell", "Roswell", "Pecos", -104.52, 33.39, 1, ""),
 ("Salt_Lake_City", "Salt Lake City", "Utah", -111.89, 40.76, 4, "c"),
 ("Provo", "Provo", "Wasatch", -111.66, 40.23, 1, ""),
 ("St_George", "St. George", "Dixie", -113.58, 37.10, 1, ""),
 ("Grand_Junction", "Grand Junction", "Western Slope", -108.55, 39.06, 1, "c"),
 ("Phoenix", "Phoenix", "Arizona", -112.07, 33.45, 4, ""),
 ("Tucson", "Tucson", "Sonoran Desert", -110.97, 32.22, 3, "c"),
 ("Flagstaff", "Flagstaff", "Colorado Plateau", -111.65, 35.20, 2, "c"),
 ("Las_Vegas", "Las Vegas", "Nevada", -115.14, 36.17, 3, ""),
 ("Reno", "Reno", "Washoe", -119.81, 39.53, 2, "c"),
 ("Elko", "Elko", "Humboldt", -115.76, 40.83, 1, ""),
 ("Los_Angeles", "Los Angeles", "California", -118.24, 34.05, 5, "pH"),
 ("San_Diego", "San Diego", "Southern California", -117.16, 32.72, 4, "p"),
 ("Bakersfield", "Bakersfield", "Kern", -119.02, 35.37, 2, ""),
 ("Fresno", "Fresno", "San Joaquin", -119.79, 36.74, 3, ""),
 ("Sacramento", "Sacramento", "Sacramento Valley", -121.49, 38.58, 4, ""),
 ("San_Francisco", "San Francisco", "Golden Gate", -122.42, 37.77, 5, "p"),
 ("Redding", "Redding", "Shasta", -122.39, 40.59, 1, "c"),
 ("Eureka", "Eureka", "Redwood Coast", -124.16, 40.80, 1, "p"),
 ("Portland", "Portland", "Oregon", -122.68, 45.52, 4, ""),
 ("Eugene", "Eugene", "Willamette", -123.09, 44.05, 2, ""),
 ("Medford", "Medford", "Rogue Valley", -122.87, 42.33, 1, ""),
 ("Bend", "Bend", "High Desert", -121.32, 44.06, 1, "c"),
 ("Seattle", "Seattle", "Washington", -122.33, 47.61, 5, "p"),
 ("Spokane", "Spokane", "Inland Empire", -117.43, 47.66, 3, ""),
 ("Yakima", "Yakima", "Yakima Valley", -120.51, 46.60, 1, ""),
 ("Boise", "Boise", "Idaho", -116.20, 43.62, 3, "c"),
 ("Pocatello", "Pocatello", "Snake River", -112.45, 42.87, 1, ""),
 ("Coeur_d_Alene", "Coeur d'Alene", "Idaho Panhandle", -116.78, 47.68, 1, ""),
 ("Billings", "Billings", "Montana", -108.50, 45.78, 3, "c"),
 ("Missoula", "Missoula", "Bitterroot", -114.00, 46.87, 2, "c"),
 ("Great_Falls", "Great Falls", "Upper Missouri", -111.30, 47.50, 1, ""),
 ("Bozeman", "Bozeman", "Gallatin", -111.04, 45.68, 1, ""),
 ("Sheridan", "Sheridan", "Powder River", -106.96, 44.80, 1, "c"),
 # --- Canada
 ("Toronto", "Toronto", "Ontario", -79.38, 43.65, 5, "H"),
 ("Ottawa", "Ottawa", "Outaouais", -75.70, 45.42, 4, "c"),
 ("Kingston", "Kingston", "Thousand Islands", -76.48, 44.23, 2, "c"),
 ("London_ON", "London", "Southwestern Ontario", -81.25, 42.98, 2, ""),
 ("Sudbury", "Sudbury", "Nickel Belt", -80.99, 46.49, 2, ""),
 ("North_Bay", "North Bay", "Nipissing", -79.46, 46.31, 1, ""),
 ("Sault_Ste_Marie", "Sault Ste. Marie", "Algoma", -84.33, 46.52, 1, "c"),
 ("Thunder_Bay", "Thunder Bay", "Superior North", -89.25, 48.38, 2, "p"),
 ("Timmins", "Timmins", "Porcupine", -81.33, 48.48, 1, ""),
 ("Kenora", "Kenora", "Lake of the Woods", -94.49, 49.77, 1, ""),
 ("Saguenay", "Saguenay", "Saguenay", -71.07, 48.43, 2, ""),
 ("Trois_Rivieres", "Trois-Rivières", "Mauricie", -72.54, 46.34, 1, ""),
 ("Sherbrooke", "Sherbrooke", "Estrie", -71.89, 45.40, 1, ""),
 ("Val_d_Or", "Val-d'Or", "Abitibi", -77.78, 48.10, 1, ""),
 ("Rimouski", "Rimouski", "Bas-Saint-Laurent", -68.52, 48.45, 1, "p"),
 ("Sept_Iles", "Sept-Îles", "Côte-Nord", -66.38, 50.21, 1, "p"),
 ("Gaspe", "Gaspé", "Gaspésie", -64.48, 48.83, 1, "p"),
 ("Saint_John", "Saint John", "New Brunswick", -66.06, 45.27, 2, "p"),
 ("Moncton", "Moncton", "Acadie", -64.78, 46.09, 1, ""),
 ("Charlottetown", "Charlottetown", "Prince Edward Island", -63.13, 46.24, 1, "p"),
 ("Sydney_NS", "Sydney", "Cape Breton", -60.19, 46.14, 1, "p"),
 ("St_Johns", "St. John's", "Newfoundland", -52.71, 47.56, 3, "pc"),
 ("Corner_Brook", "Corner Brook", "Western Newfoundland", -57.95, 48.95, 1, "p"),
 ("Goose_Bay", "Goose Bay", "Lake Melville", -60.42, 53.30, 1, ""),
 ("Schefferville", "Schefferville", "Nunavik", -66.82, 54.80, 1, ""),
 ("Chibougamau", "Chibougamau", "Eeyou Istchee", -74.37, 49.91, 1, ""),
 ("Brandon", "Brandon", "Westman", -99.95, 49.85, 1, ""),
 ("Thompson", "Thompson", "Northern Manitoba", -97.85, 55.74, 1, ""),
 ("The_Pas", "The Pas", "Opaskwayak", -101.25, 53.83, 1, ""),
 ("Regina", "Regina", "Qu'Appelle", -104.62, 50.45, 2, ""),
 ("Prince_Albert", "Prince Albert", "Parkland", -105.75, 53.20, 1, ""),
 ("Lloydminster", "Lloydminster", "Battle River", -110.00, 53.28, 1, ""),
 ("Calgary", "Calgary", "Alberta", -114.07, 51.05, 3, "c"),
 ("Edmonton", "Edmonton", "North Saskatchewan", -113.49, 53.55, 3, "c"),
 ("Lethbridge", "Lethbridge", "Oldman River", -112.84, 49.69, 1, ""),
 ("Fort_McMurray", "Fort McMurray", "Wood Buffalo", -111.38, 56.73, 1, ""),
 ("Grande_Prairie", "Grande Prairie", "Peace River", -118.80, 55.17, 1, ""),
 ("Vancouver", "Vancouver", "British Columbia", -123.12, 49.28, 4, "p"),
 ("Kamloops", "Kamloops", "Thompson", -120.33, 50.67, 1, "c"),
 ("Kelowna", "Kelowna", "Okanagan", -119.50, 49.89, 1, ""),
 ("Prince_George", "Prince George", "Cariboo", -122.75, 53.92, 1, "c"),
 ("Prince_Rupert", "Prince Rupert", "Skeena", -130.32, 54.31, 1, "p"),
 ("Fort_St_John", "Fort St. John", "Peace Country", -120.85, 56.25, 1, ""),
 ("Fort_Nelson", "Fort Nelson", "Liard", -122.70, 58.81, 1, ""),
 ("Yellowknife", "Yellowknife", "Northwest Territories", -114.37, 62.45, 1, ""),
 ("Hay_River", "Hay River", "Deh Cho", -115.80, 60.82, 1, ""),
 ("Whitehorse", "Whitehorse", "Yukon Territory", -135.06, 60.72, 2, "c"),
 ("Dawson", "Dawson", "Klondike", -139.43, 64.06, 1, ""),
 ("Anchorage", "Anchorage", "Alaska", -149.90, 61.22, 3, "p"),
 ("Fairbanks", "Fairbanks", "Interior Alaska", -147.72, 64.84, 2, ""),
 ("Juneau", "Juneau", "Inside Passage", -134.42, 58.30, 1, "p"),
 ("Bethel", "Bethel", "Kuskokwim", -161.76, 60.79, 1, ""),
 ("Dillingham", "Dillingham", "Bristol Bay", -158.46, 59.04, 1, "p"),
 ("Valdez", "Valdez", "Prince William Sound", -146.35, 61.13, 1, "p"),
 ("Churchill", "Churchill", "Kivalliq", -94.16, 58.77, 1, "p"),
 ("Attawapiskat", "Attawapiskat", "Mushkegowuk", -82.43, 52.93, 1, ""),
 ("Pickle_Lake", "Pickle Lake", "Kenoran Shield", -90.19, 51.47, 1, ""),
 ("Radisson", "Radisson", "La Grande", -77.62, 53.79, 1, ""),
 # --- Mexico
 ("Guadalajara", "Guadalajara", "Jalisco", -103.35, 20.66, 5, "H"),
 ("Monterrey", "Monterrey", "Nuevo León", -100.31, 25.69, 5, "c"),
 ("Puebla", "Puebla", "Puebla", -98.20, 19.04, 4, ""),
 ("Veracruz", "Veracruz", "Veracruz", -96.13, 19.17, 4, "p"),
 ("Oaxaca", "Oaxaca", "Oaxaca", -96.73, 17.07, 3, "c"),
 ("Acapulco", "Acapulco", "Guerrero", -99.88, 16.85, 3, "p"),
 ("Morelia", "Morelia", "Michoacán", -101.19, 19.70, 3, ""),
 ("Guanajuato", "Guanajuato", "Bajío", -101.26, 21.02, 3, ""),
 ("Queretaro", "Querétaro", "Querétaro", -100.39, 20.59, 2, ""),
 ("Zacatecas", "Zacatecas", "Zacatecas", -102.58, 22.77, 3, "c"),
 ("San_Luis_Potosi", "San Luis Potosí", "Potosí", -100.98, 22.15, 3, ""),
 ("Aguascalientes", "Aguascalientes", "Aguascalientes", -102.29, 21.88, 2, ""),
 ("Durango", "Durango", "Durango", -104.66, 24.02, 3, "c"),
 ("Torreon", "Torreón", "La Laguna", -103.41, 25.54, 3, ""),
 ("Saltillo", "Saltillo", "Coahuila", -101.00, 25.42, 2, "c"),
 ("Monclova", "Monclova", "Coahuila Norte", -101.42, 26.91, 1, ""),
 ("Chihuahua", "Chihuahua", "Chihuahua", -106.09, 28.63, 3, "c"),
 ("Ciudad_Juarez", "Ciudad Juárez", "Paso del Norte", -106.42, 31.69, 2, ""),
 ("Parral", "Hidalgo del Parral", "Parral", -105.67, 26.93, 1, ""),
 ("Mazatlan", "Mazatlán", "Southern Sinaloa", -106.41, 23.22, 2, "p"),
 ("Los_Mochis", "Los Mochis", "Northern Sinaloa", -108.99, 25.79, 1, "p"),
 ("Guaymas", "Guaymas", "Yaqui", -110.90, 27.92, 1, "p"),
 ("Hermosillo", "Hermosillo", "Sonora Coast", -110.96, 29.07, 2, ""),
 ("Nogales", "Nogales", "Pimería Alta", -110.94, 31.31, 1, "c"),
 ("Tepic", "Tepic", "Nayarit", -104.89, 21.50, 2, ""),
 ("Colima", "Colima", "Colima", -103.72, 19.24, 1, "p"),
 ("Tijuana", "Tijuana", "Baja California Norte", -117.04, 32.51, 2, "p"),
 ("Ensenada", "Ensenada", "Ensenada", -116.60, 31.87, 1, "p"),
 ("La_Paz", "La Paz", "Baja California Sur", -110.31, 24.14, 2, "p"),
 ("Tampico", "Tampico", "Tamaulipas", -97.86, 22.25, 3, "p"),
 ("Matamoros", "Matamoros", "Lower Rio Grande", -97.50, 25.87, 2, "p"),
 ("Ciudad_Victoria", "Ciudad Victoria", "Tamaulipas Sierra", -99.13, 23.74, 1, ""),
 ("Pachuca", "Pachuca", "Hidalgo", -98.73, 20.10, 2, ""),
 ("Toluca", "Toluca", "Toluca Valley", -99.66, 19.29, 2, ""),
 ("Cuernavaca", "Cuernavaca", "Morelos", -99.23, 18.92, 1, ""),
 ("Villahermosa", "Villahermosa", "Tabasco", -92.93, 17.99, 2, ""),
 ("Tuxtla", "Tuxtla Gutiérrez", "Chiapas", -93.12, 16.75, 2, "c"),
 ("Merida_MX", "Mérida", "Yucatán", -89.62, 20.97, 3, ""),
 ("Campeche", "Campeche", "Campeche", -90.53, 19.85, 2, "p"),
]

SA = [
 # --- Colombia
 ("Barranquilla", "Barranquilla", "Atlántico", -74.80, 10.96, 4, "p"),
 ("Valledupar", "Valledupar", "Cesar", -73.25, 10.46, 2, ""),
 ("Monteria", "Montería", "Córdoba", -75.88, 8.75, 2, ""),
 ("Sincelejo", "Sincelejo", "Sucre", -75.40, 9.30, 1, ""),
 ("Bucaramanga", "Bucaramanga", "Santander", -73.12, 7.12, 3, "c"),
 ("Cucuta", "Cúcuta", "Norte de Santander", -72.50, 7.89, 3, ""),
 ("Barrancabermeja", "Barrancabermeja", "Magdalena Medio", -73.85, 7.07, 1, ""),
 ("Manizales", "Manizales", "Caldas", -75.50, 5.07, 2, "c"),
 ("Ibague", "Ibagué", "Tolima", -75.23, 4.44, 2, ""),
 ("Cali", "Cali", "Valle del Cauca", -76.53, 3.45, 5, "H"),
 ("Buenaventura", "Buenaventura", "Pacífico", -77.03, 3.88, 1, "p"),
 ("Quibdo", "Quibdó", "Chocó", -76.66, 5.69, 1, ""),
 ("Neiva", "Neiva", "Huila", -75.28, 2.93, 2, ""),
 ("Pasto", "Pasto", "Nariño", -77.28, 1.21, 2, "c"),
 ("Tunja", "Tunja", "Boyacá", -73.36, 5.53, 2, "c"),
 ("Villavicencio", "Villavicencio", "Meta", -73.63, 4.14, 3, ""),
 ("Yopal", "Yopal", "Casanare", -72.40, 5.34, 1, ""),
 ("Arauca", "Arauca", "Arauca", -70.76, 7.08, 1, ""),
 ("Puerto_Carreno", "Puerto Carreño", "Vichada", -67.49, 6.19, 1, ""),
 ("San_Jose_Guaviare", "San José del Guaviare", "Guaviare", -72.64, 2.57, 1, ""),
 ("Puerto_Inirida", "Puerto Inírida", "Guainía", -67.92, 3.87, 1, ""),
 ("Mocoa", "Mocoa", "Putumayo", -76.65, 1.15, 1, ""),
 ("Leticia", "Leticia", "Amazonas", -69.94, -4.20, 1, ""),
 ("Puerto_Gaitan", "Puerto Gaitán", "Altillanura", -72.08, 4.31, 1, ""),
 # --- Venezuela
 ("Maracay", "Maracay", "Aragua", -67.60, 10.25, 4, ""),
 ("Barquisimeto", "Barquisimeto", "Lara", -69.32, 10.07, 3, ""),
 ("Merida_VE", "Mérida", "Andes", -71.14, 8.59, 2, "c"),
 ("Valera", "Valera", "Trujillo", -70.60, 9.32, 1, ""),
 ("San_Cristobal", "San Cristóbal", "Táchira", -72.23, 7.77, 2, "c"),
 ("Maturin", "Maturín", "Monagas", -63.18, 9.75, 2, ""),
 ("Ciudad_Guayana", "Ciudad Guayana", "Caroní", -62.65, 8.29, 3, ""),
 ("Tucupita", "Tucupita", "Delta Amacuro", -62.05, 9.06, 1, "p"),
 ("Calabozo", "Calabozo", "Guárico", -67.43, 8.92, 1, ""),
 ("San_Carlos", "San Carlos", "Cojedes", -68.35, 9.66, 1, ""),
 ("Puerto_Ayacucho", "Puerto Ayacucho", "Amazonas Venezolano", -67.62, 5.66, 2, ""),
 ("Tumeremo", "Tumeremo", "Cuyuní", -61.50, 7.30, 1, ""),
 ("Canaima", "Canaima", "Gran Sabana", -62.85, 6.24, 1, "c"),
 ("Caicara", "Caicara", "Orinoco Medio", -66.17, 7.64, 1, ""),
 ("San_Carlos_RN", "San Carlos de Río Negro", "Alto Negro", -67.05, 1.92, 1, ""),
 ("La_Esmeralda", "La Esmeralda", "Alto Orinoco", -65.55, 3.17, 1, ""),
 # --- Guianas
 ("Lethem", "Lethem", "Rupununi", -59.80, 3.38, 1, ""),
 ("Linden", "Linden", "Demerara", -58.30, 6.00, 1, ""),
 ("Nieuw_Nickerie", "Nieuw Nickerie", "Nickerie", -56.98, 5.95, 1, "p"),
 ("Saint_Laurent", "Saint-Laurent", "Maroni", -54.03, 5.50, 1, ""),
 ("Saul", "Saül", "Inini", -53.20, 3.62, 1, ""),
 ("Apoera", "Apoera", "Sipaliwini", -56.30, 3.30, 1, ""),
 # --- Ecuador / Peru
 ("Esmeraldas", "Esmeraldas", "Esmeraldas", -79.65, 0.97, 2, "p"),
 ("Manta", "Manta", "Manabí", -80.72, -0.95, 2, "p"),
 ("Riobamba", "Riobamba", "Chimborazo", -78.65, -1.67, 3, "c"),
 ("Loja", "Loja", "Loja", -79.20, -4.00, 2, "c"),
 ("Ibarra", "Ibarra", "Imbabura", -78.12, 0.35, 1, ""),
 ("Nueva_Loja", "Nueva Loja", "Sucumbíos", -76.89, 0.08, 1, ""),
 ("Puyo", "Puyo", "Pastaza", -78.00, -1.49, 1, ""),
 ("Macas", "Macas", "Morona", -78.12, -2.30, 1, ""),
 ("Piura", "Piura", "Piura", -80.63, -5.19, 3, ""),
 ("Chiclayo", "Chiclayo", "Lambayeque", -79.84, -6.77, 3, "p"),
 ("Huaraz", "Huaraz", "Áncash", -77.53, -9.53, 2, "c"),
 ("Chimbote", "Chimbote", "Santa", -78.58, -9.07, 1, "p"),
 ("Tarapoto", "Tarapoto", "San Martín", -76.36, -6.49, 2, ""),
 ("Yurimaguas", "Yurimaguas", "Alto Amazonas", -76.10, -5.90, 1, ""),
 ("Huanuco", "Huánuco", "Huánuco", -76.24, -9.93, 2, "c"),
 ("Contamana", "Contamana", "Ucayali Bajo", -75.00, -7.33, 1, ""),
 ("Requena", "Requena", "Requena", -73.84, -5.06, 1, ""),
 ("Jaen", "Jaén", "Marañón", -78.81, -5.71, 1, ""),
 ("Atalaya", "Atalaya", "Gran Pajonal", -73.77, -10.73, 1, ""),
 # --- Brazil, Amazonia
 ("Rio_Branco", "Rio Branco", "Alto Acre", -67.81, -9.97, 3, ""),
 ("Cruzeiro_do_Sul", "Cruzeiro do Sul", "Juruá", -72.67, -7.63, 2, ""),
 ("Tabatinga", "Tabatinga", "Alto Solimões", -69.94, -4.25, 1, ""),
 ("Eirunepe", "Eirunepé", "Juruá Médio", -69.87, -6.66, 1, ""),
 ("Labrea", "Lábrea", "Purus", -64.80, -7.26, 1, ""),
 ("Humaita", "Humaitá", "Madeira Alto", -63.02, -7.51, 1, ""),
 ("Coari", "Coari", "Coari", -63.14, -4.08, 1, ""),
 ("Barcelos", "Barcelos", "Médio Negro", -62.93, -0.97, 1, ""),
 ("Parintins", "Parintins", "Baixo Amazonas", -56.73, -2.63, 2, ""),
 ("Itacoatiara", "Itacoatiara", "Itacoatiara", -58.44, -3.14, 1, ""),
 ("Manicore", "Manicoré", "Madeira Médio", -61.30, -5.80, 1, ""),
 ("Borba", "Borba", "Mura", -59.60, -4.39, 1, ""),
 ("Maues", "Maués", "Maué", -57.70, -3.38, 1, ""),
 ("Itaituba", "Itaituba", "Tapajós Médio", -55.98, -4.28, 2, ""),
 ("Jacareacanga", "Jacareacanga", "Mundurucânia", -57.75, -6.22, 1, ""),
 ("Obidos", "Óbidos", "Trombetas", -55.52, -1.90, 1, ""),
 ("Monte_Alegre", "Monte Alegre", "Ererê", -54.07, -2.00, 1, ""),
 ("Breves", "Breves", "Marajó", -50.48, -1.68, 1, "p"),
 ("Cameta", "Cametá", "Tocantins Baixo", -49.50, -2.24, 1, ""),
 ("Tucurui", "Tucuruí", "Tucuruí", -49.67, -3.77, 1, ""),
 ("Paragominas", "Paragominas", "Capim", -47.35, -2.99, 1, ""),
 ("Braganca", "Bragança", "Bragantina", -46.77, -1.05, 1, "p"),
 ("Imperatriz", "Imperatriz", "Tocantina", -47.49, -5.53, 3, ""),
 ("Araguaina", "Araguaína", "Bico do Papagaio", -48.20, -7.19, 2, ""),
 ("Redencao", "Redenção", "Araguaia", -50.03, -8.03, 1, ""),
 ("Sao_Felix", "São Félix do Xingu", "Alto Xingu", -51.99, -6.64, 1, ""),
 ("Novo_Progresso", "Novo Progresso", "Cachimbo", -55.38, -7.05, 1, "c"),
 ("Alta_Floresta", "Alta Floresta", "Teles Pires", -56.08, -9.87, 1, ""),
 ("Ariquemes", "Ariquemes", "Rondônia", -63.04, -9.91, 1, ""),
 ("Guajara_Mirim", "Guajará-Mirim", "Mamoré", -65.33, -10.78, 1, "c"),
 ("Palmas", "Palmas", "Jalapão", -48.33, -10.18, 2, ""),
 ("Conceicao", "Conceição do Araguaia", "Araguaia Médio", -49.26, -8.26, 1, ""),
 # --- Brazil, Northeast
 ("Bacabal", "Bacabal", "Mearim", -44.78, -4.29, 1, ""),
 ("Caxias", "Caxias", "Itapecuru", -43.36, -4.86, 2, ""),
 ("Barra_do_Corda", "Barra do Corda", "Sertão Maranhense", -45.24, -5.50, 1, ""),
 ("Balsas", "Balsas", "Gerais de Balsas", -46.04, -7.53, 2, ""),
 ("Floriano", "Floriano", "Médio Parnaíba", -43.02, -6.77, 1, ""),
 ("Picos", "Picos", "Guaribas", -41.47, -7.08, 1, ""),
 ("Parnaiba", "Parnaíba", "Delta", -41.78, -2.90, 2, "p"),
 ("Sobral", "Sobral", "Acaraú", -40.35, -3.69, 2, ""),
 ("Crateus", "Crateús", "Inhamuns", -40.67, -5.18, 1, ""),
 ("Juazeiro_do_Norte", "Juazeiro do Norte", "Cariri", -39.31, -7.21, 3, ""),
 ("Quixada", "Quixadá", "Sertão Central", -39.02, -4.97, 1, ""),
 ("Mossoro", "Mossoró", "Oeste Potiguar", -37.34, -5.19, 2, ""),
 ("Campina_Grande", "Campina Grande", "Paraíba", -35.88, -7.23, 3, ""),
 ("Joao_Pessoa", "João Pessoa", "Paraíba Litoral", -34.86, -7.12, 3, "p"),
 ("Caruaru", "Caruaru", "Agreste", -35.98, -8.28, 2, ""),
 ("Garanhuns", "Garanhuns", "Agreste Meridional", -36.49, -8.89, 1, ""),
 ("Petrolina", "Petrolina", "São Francisco", -40.50, -9.39, 3, ""),
 ("Paulo_Afonso", "Paulo Afonso", "Baixo São Francisco", -38.21, -9.40, 1, "c"),
 ("Maceio", "Maceió", "Alagoas", -35.73, -9.67, 4, "p"),
 ("Serra_Talhada", "Serra Talhada", "Pajeú", -38.29, -7.99, 1, ""),
 ("Patos", "Patos", "Sertão Paraibano", -37.28, -7.02, 1, ""),
 ("Sao_Raimundo", "São Raimundo Nonato", "Serra da Capivara", -42.70, -9.00, 1, "c"),
 ("Bom_Jesus", "Bom Jesus", "Gurguéia", -44.36, -9.07, 1, ""),
 ("Oeiras", "Oeiras", "Canindé", -42.13, -7.02, 1, ""),
 ("Iguatu", "Iguatu", "Jaguaribe", -39.30, -6.36, 1, ""),
 ("Salgueiro", "Salgueiro", "Sertão Pernambucano", -39.12, -8.07, 1, ""),
]

# The Caribbean has no real place on this map: its Taino chiefdoms sit in the meadow band under Libya. These are
# placed by farthest-point fill inside those provinces, most important first, west to east.
CARIB = [   # (key, settlement, province display, importance, flags, Taino province it goes into)
 ("Havana", "La Habana", "La Habana", 4, "p", "Cubanacan"),
 ("Santo_Domingo", "Santo Domingo", "Ozama", 4, "p", "Higuey"),
 ("Port_au_Prince", "Port-au-Prince", "Ouest", 3, "p", "Xaragua"),
 ("Santiago_de_Cuba", "Santiago de Cuba", "Oriente", 3, "pc", "Cubanacan"),
 ("San_Juan", "San Juan", "Puerto Rico", 3, "pc", "Higuey"),
 ("Kingston", "Kingston", "Jamaica", 3, "p", "Cubanacan"),
 ("Cap_Haitien", "Cap-Haïtien", "Nord", 2, "c", "Maguana"),
 ("Camaguey", "Camagüey", "Camagüey", 2, "", "Cubanacan"),
 ("Port_of_Spain", "Port of Spain", "Trinidad", 2, "p", "Xaragua"),
 ("Santiago_Caballeros", "Santiago de los Caballeros", "Cibao Valley", 2, "", "Maguana"),
 ("Ponce", "Ponce", "Borinquen Sur", 1, "", "Higuey"),
 ("Nassau", "Nassau", "Bahamas", 1, "p", "Cubanacan"),
]
TAINO = ("Xaragua_Province", "Maguana_Province", "Higuey_Province", "Cubanacan_Province")
CARIB_MIN = 16


def level(imp, castle, huge):
    if castle:   # citadels for the big strongholds (2026-11-15: castles one tier up)
        return {5: "large_city", 4: "large_city", 3: "city", 2: "large_town", 1: "village"}[imp]
    if huge:
        return "huge_city"
    return {5: "large_city", 4: "city", 3: "large_town", 2: "town", 1: "village"}[imp]


if __name__ == "__main__":
    # spacing (tiles) to any settlement by importance: big cities may sit tighter, villages need room
    NEED_NA = {5: 11, 4: 12, 3: 16, 2: 20, 1: 25}
    NEED_SA = {5: 11, 4: 12, 3: 16, 2: 20, 1: 26}
    OUT = sys.argv[sys.argv.index("--out") + 1] if "--out" in sys.argv else os.path.join(HERE, "regions_americas_dense.json")
    sys.path.insert(0, HERE)
    from worldlib import tga_read
    MOD = os.path.dirname(os.path.dirname(HERE))
    base = os.path.join(MOD, "data", "world", "maps", "base")
    reg = tga_read(os.path.join(base, "map_regions.tga"))[0]
    hei = tga_read(os.path.join(base, "map_heights.tga"))[0]
    gro = tga_read(os.path.join(base, "map_ground_types.tga"))[0]
    TH, TW = reg.shape[:2]
    # Americas provinces = those of the americas + arabia specs, taino included; donors must be one of these
    am = json.load(open(os.path.join(HERE, "regions_americas.json"), encoding="utf-8"))["new"]
    sett = np.argwhere((reg == 0).all(-1))
    existing = [(int(x), int(y)) for y, x in sett]
    rt = open(os.path.join(base, "descr_regions.txt"), encoding="latin-1").read()
    pcol = {}
    for m in re.finditer(r"(?ms)^(\S+)\s*\n(.*?)(?=^\S|\Z)", rt):
        ls = [l.strip() for l in m.group(2).splitlines() if l.strip()]
        if ls and ls[0].startswith("legion"):
            ls = ls[1:]
        if len(ls) > 3 and re.fullmatch(r"\d+ \d+ \d+", ls[3]):
            pcol[m.group(1)] = tuple(map(int, ls[3].split()))
    am_cols = {pcol[e["prov"]] for e in am if e["prov"] in pcol}
    names = set(re.findall(r"(?m)^\t(\w+)\s*$", rt)) | set(re.findall(r"(?m)^(\w+)\s*$", rt))
    ntxt = open(os.path.join(MOD, "data", "text", "imperial_campaign_regions_and_settlement_names.txt"), encoding="utf-16").read()
    disp_used = set(re.findall(r"\}([^\r\n]+)", ntxt))
    BAD = {(0, 64, 0), (98, 65, 65), (64, 64, 64), (196, 128, 128), (0, 255, 128)}

    def ok_tile(x, y):
        if not (0 < x < TW - 1 and 0 < y < TH - 1):
            return False
        if tuple(int(v) for v in reg[y, x]) not in am_cols:
            return False
        v = hei[2 * y + 1, 2 * x + 1]
        if v[0] == 0 and v[1] == 0:
            return False
        return tuple(int(v) for v in gro[2 * y + 1, 2 * x + 1]) not in BAD

    def ok_tile_any(x, y, cols):
        if tuple(int(v) for v in reg[y, x]) not in cols:
            return False
        if any(tuple(int(v) for v in reg[y + a, x + b]) not in cols for a in (-2, 0, 2) for b in (-2, 0, 2)):
            return False
        v = hei[2 * y + 1, 2 * x + 1]
        return not (v[0] == 0 and v[1] == 0) and tuple(int(v) for v in gro[2 * y + 1, 2 * x + 1]) not in BAD

    def near_ok(c, rad=4):
        x, y = c
        return any(ok_tile(x + dx, y + dy) for dx in range(-rad, rad + 1) for dy in range(-rad, rad + 1) if dx * dx + dy * dy <= rad * rad)

    cands = [(e, na_p(e[3], e[4]), "NA") for e in NA] + [(e, sa_p(e[3], e[4]), "SA") for e in SA]
    # importance first; inside a tier, cities with more room first (so a crowded small one does not block a free one)
    cands.sort(key=lambda c: -c[0][5])
    chosen, skipped = [], []
    for e, p, part in cands:
        key = e[0]
        if key in names:
            skipped.append((key, "name clash")); continue
        if not near_ok(p):
            skipped.append((key, "not on Americas land")); continue
        d_ex = min(math.dist(p, q) for q in existing)
        d_ch = min([math.dist(p, c["centre"]) for c in chosen] or [1e9])
        need = {"NA": NEED_NA, "SA": NEED_SA}[part][e[5]]
        if min(d_ex, d_ch) < need:
            skipped.append((key, f"crowded {min(d_ex, d_ch):.0f}")); continue
        castle = "c" in e[6]
        lvl = level(e[5], castle, "H" in e[6])
        disp = e[1] if e[1] not in disp_used else e[1]
        chosen.append(dict(sett=key, prov=key + "_Province", disp=e[2], sett_disp=e[1], centre=list(p), rad=5,
                           kind="castle" if castle else "town", level=lvl, imp=e[5], port="p" in e[6], part=part,
                           pop={"village": 600, "town": 2000, "large_town": 5000, "city": 10000, "large_city": 18000, "huge_city": 30000}[lvl]))
    # Caribbean fill
    tcols = {pcol[p_] for p_ in TAINO if p_ in pcol}
    land_sea = (hei[1::2, 1::2][:TH, :TW, 0] == 0) & (hei[1::2, 1::2][:TH, :TW, 1] == 0)
    ys, xs = np.where(np.isin(reg.reshape(-1, 3).view([("", reg.dtype)] * 3).ravel(),
                              np.array([tuple(c) for c in tcols], dtype=[("", reg.dtype)] * 3)).reshape(TH, TW))
    pool = [(int(x), int(y)) for y, x in zip(ys, xs) if ok_tile_any(x, y, tcols)]
    for key, sd, pd, imp, fl, home in CARIB:
        if key in names:
            skipped.append((key, "name clash")); continue
        pts = existing + [tuple(c["centre"]) for c in chosen]
        best_ = None
        hc = pcol[home + "_Province"]
        for q in pool:
            if tuple(int(v) for v in reg[q[1], q[0]]) != hc:
                continue
            d = min(math.dist(q, r_) for r_ in pts)
            # coastal cities prefer the shore (sea within 3 tiles), inland ones prefer the interior
            sea_near = land_sea[max(0, q[1] - 3):q[1] + 4, max(0, q[0] - 3):q[0] + 4].any()
            sc = d + (6 if ("p" in fl) == bool(sea_near) else 0)
            if d >= CARIB_MIN and (best_ is None or sc > best_[0]):
                best_ = (sc, q)
        if best_ is None:
            skipped.append((key, "no room in the Taino band")); continue
        castle = "c" in fl; lvl = level(imp, castle, False)
        chosen.append(dict(sett=key, prov=key + "_Province", disp=pd, sett_disp=sd, centre=list(best_[1]), rad=3,
                           kind="castle" if castle else "town", level=lvl, imp=imp, port="p" in fl, part="CARIB",
                           pop={"village": 600, "town": 2000, "large_town": 5000, "city": 10000, "large_city": 18000, "huge_city": 30000}[lvl]))
    # display names already used elsewhere (settlement or province), and repeated province names
    for c in chosen:
        if c["sett_disp"] in disp_used:
            print("  NOTE settlement display used already:", c["sett_disp"])
        if c["disp"] in disp_used:
            print("  NOTE province display used already:", c["disp"], "for", c["sett"])
    from collections import Counter as _C
    for k_, n_ in _C(c["disp"] for c in chosen).items():
        if n_ > 1:
            print("  NOTE province display repeated:", k_)
    print(f"chosen {len(chosen)}: NA {sum(c['part'] == 'NA' for c in chosen)}, SA {sum(c['part'] == 'SA' for c in chosen)}, Caribbean {sum(c['part'] == 'CARIB' for c in chosen)}")
    from collections import Counter
    print(Counter((c["kind"], c["level"]) for c in chosen))
    for k, why in skipped:
        print("  skip", k, why)
    json.dump({"_doc": "Denser Americas (2026-11-15), generated by americas_dense_spec.py", "new": chosen},
              open(OUT, "w", encoding="utf-8"), indent=1, ensure_ascii=False)
    print("->", OUT)
