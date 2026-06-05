rm(list = ls())

##### --- PSDRF data processing (without ui) --- #####
library(easypackages)
library(lubridate)  # gestion des dates
suppressMessages(
  packages(
    "stringr", "openxlsx", "rmarkdown", "tools",
    "tidyr", "dplyr", "gWidgets2", "gWidgets2tcltk", "knitr", "maptools",
    "xtable", "ggplot2", "ggrepel", "ggthemes", "scales", "gridExtra",
    "rgeos", "rgdal", "gdata", "grid", "fmsb", "rlang", "tcltk","reshape2", "sf"
  )
)

# répertoire administrateur :
repPSDRF <- tk_choose.dir(
  default = getwd(),
  caption = "Choix du répertoire de travail"
)
setwd(repPSDRF)
source(
  file.path("scripts/PermPSDRF2/annexes.R"), 
  encoding = 'UTF-8', echo = TRUE
)



##### INTERFACES
# répertoire administrateur :
repPSDRF <- tk_choose.dir(
  default = getwd(),
  caption = "Choix du répertoire de travail"
)
setwd(repPSDRF)
source(
  file.path("scripts/PermPSDRF2/annexes.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/psdrf_Widgets.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/create_choosing_group_combination_ui.R"), 
  encoding = 'UTF-8', echo = TRUE
)
# chargement du script
source(
  file.path("scripts/PermPSDRF2/psdrf_Codes.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/psdrf_Xls2Rdata.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/psdrf_Verif.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/psdrf_Calculs.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/psdrf_Calculs.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/psdrf_AgregArbres.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/psdrf_AgregPlacettes.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/psdrf_Tables2Xls.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/psdrf_ShapesPlac.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/psdrf_EditCarnet.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/psdrf_EditFichesRem.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/psdrf_EditPlansArbres.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/psdrf_ClasseurRem.R"), 
  encoding = 'UTF-8', echo = TRUE
)


Interface_Traitement()










