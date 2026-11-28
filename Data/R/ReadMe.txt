This folder contains R input data used for the statistical analysis of McDonald et al. 2026. Details on the analysis can be found in the Methods section of that paper.

Users will need to rerun our whole sequence of 7 R codes to completely replicate our analysis, beginning with the input files contained here. See the Code Readme.txt for details.

Input datasets for the R code series include:
Area_km.csv = Output from GEE code. The land area of each grid cell of the ~1km global grid.
AT_km.csv = Output from GEE code. The air temperature of each grid cell of the ~1km global grid. See Methods for details on the source of this data.

DEM_km.csv = Output from GEE code. The elevation, in m, of each grid cell of the ~1km global grid. See Methods for details on the source of this data.

LC_km.csv = Output from GEE code. The fraction land cover for tree cover and impervious of each grid cell of the ~1km global grid, calculated from Worldcover data. See Methods for details on the source of this data.

LST_km.csv = Output from GEE code. The Land Surface Temperature (in degrees C) of each grid cell of the ~1km global grid. See Methods for details on the source of this data.

Pop_km.csv = Output from GEE code. The population of each grid cell of the ~1km global grid. See Methods for details on the source of this data.

NDVI_km.csv = Output from GEE code. The normalized difference of vegetation index (NDVI) of each grid cell of the ~1km global grid. Not used in final manuscript, but included here for thoroughness.

ESA_km_other.csv = Output from GEE code. The fraction land cover for other land covers of each grid cell of the ~1km global grid, calculated from Worldcover data. See Methods for details on the source of this data.

Rur_km.csv = Output from GEE code. The rural reference temperature for each FUA, used in calculating the urban heat island effect for Figure 7. See Methods for details on the source of this data.

EVI_km_global.csv = Global contextual information for each grid cell of the ~1km global grid

Naturescapes_30_FUA_table_just_eFUA_ID.csv = At one point in the code, we selected out 30 FUAs for visualization. There were 30 FUAs that were study sites for another project, called Naturescapes. Not used in final manuscript, but included here for thoroughness.

EVI_kn_AI_and_Koppen.csv = Aridity Index and Koppen values of each grid cell of the ~1km global grid. See Methods for details on the source of this data. This data was derived from GIS work in ArcGIS Pro.

world-bank-income-groups.csv = the World Bank income group categories for each country globally. See Methods for details on the source of this data.

income_ppp_2020.csv = the World Bank income, in per-capita USD2020 PPP, for each country globally. See Methods for details on the source of this data.

EVI_km_point_w_tasmax_constrained.csv = the results of the Climate Change Analysis code, processed through ArcGIS Pro, to calculate the daily max temperature in summer months for a constrained set of GCM ensemble members, for each grid cell of the ~1km global grid. See Methods for details on the source of this data.

iTCA_Output (folder) = Output from the i-Tree Cool Air model for the base case, used in the script to process that data.
iTCA_Output_alt (folder) = Output from the i-Tree Cool Air model for the alt case (i.e., no tree cover), used in the script to process that data.
Metadata.csv = Metadata from the i-Tree Cool Air model output.

For completeness, we also include in this folder the geospatial information that came from the GEE analysis. This information, at least the attribute values, is the same as in many of the above datafiles, but the geospatial information allows spatial patterns to be visualized. Files include:
EVI_km.geojson
Rur_km.geojson