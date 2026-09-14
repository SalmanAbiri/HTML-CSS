steps

# read and write from excel

1. barley
2. orange
3. rice
4. soybean
5. spring wheat
6. tea
7. coffee
8. CRDY, ...

# others

2. change dates by number of subbasins
3. change CN2, ... which is related to the crop
4. change the percentage of agriculturing

# Batch test — 24 \_test.mgt files

python run.py --test

# Interactive single run

python run.py

# Non-interactive single run

python run.py --crop rice --soil Bk37-2-3c-3025 --subbasin 5 --hru-global 52 --hru-in-sub 19 --slope 2-9999

# Show tables

python run.py --list

# Or without run.py

python -m mgt_toolkit --test
