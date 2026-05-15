# OSRM Local Map Data

This directory is mounted into the optional OSRM Docker service as `/data`.

The runtime service expects prepared files named `region.osrm*`. These files are generated from:

```text
region.osm.pbf
```

Do not commit downloaded or generated OSRM map files. They are large local artifacts and are ignored by `.gitignore`.

## Setup

From the repository root:

```powershell
.\scripts\setup-osrm-myanmar.ps1
```

The script downloads the Myanmar extract when `region.osm.pbf` is missing, prepares the routing graph with the OSRM Docker image, starts the `osrm` service, and tests `http://localhost:5000`. It tries Geofabrik first, then BBBike if Geofabrik is unreachable.

This local setup uses OSRM CH mode (`osrm-contract`) for a static road network. CH is simpler and more reliable for local Windows/Docker development than MLD because it avoids the extra partition/customize artifact set.

If a previous download was interrupted, force a clean download:

```powershell
.\scripts\setup-osrm-myanmar.ps1 -ForceDownload
```

If your network blocks both automatic sources, download a PBF manually and save it as `region.osm.pbf` in this directory:

- `https://download.geofabrik.de/asia/myanmar-latest.osm.pbf`
- `https://download3.bbbike.org/osm/pbf/region/asia/myanmar.osm.pbf`

## Manual Commands

```powershell
docker compose --profile optional run --rm osrm-prep
docker compose --profile optional up -d osrm
```

The FastAPI backend uses:

- `http://localhost:5000` when running locally with `backend/.env`
- `http://osrm:5000` when running inside Docker Compose
