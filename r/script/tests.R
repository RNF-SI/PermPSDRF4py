rm(list = ls())

##### --- Library --- #####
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

##### --- Scripts --- #####
source(
  file.path("scripts/PermPSDRF2/annexes.R"), 
  encoding = 'UTF-8', echo = TRUE
)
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
  file.path("scripts/PermPSDRF2/psdrf_AgregArbres.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/psdrf_AgregPlacettes.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/psdrf_EditCarnet.R"), 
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
  file.path("scripts/PermPSDRF2/psdrf_ClasseurRem.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/psdrf_EditPlansArbres.R"), 
  encoding = 'UTF-8', echo = TRUE
)
source(
  file.path("scripts/PermPSDRF2/psdrf_EditFichesRem.R"), 
  encoding = 'UTF-8', echo = TRUE
)





##### --- Calls --- #####
# -- job 1 : import des données administrateurs
file <- "data/PSDRF_extract/excel/admin/PsdrfListes.xlsx"
psdrf_Codes(repPSDRF, file)

# -- job 2 : import des données d'inventaire
files_list <- c(
   "data/PSDRF_extract/excel/inventaires/1-Chalmessin.xlsx",
  # "data/PSDRF_extract/excel/inventaires/3-Vercors.xlsx",
  # "data/PSDRF_extract/excel/inventaires/23-Massif du Grand Ventron.xlsx",
  "data/PSDRF_extract/excel/inventaires/35-Ballons Comtois.xlsx"#,
  # "data/PSDRF_extract/excel/inventaires/87-Gorges de l'Ardèche.xlsx", # erreur Verif (GIS data missing)
  # "data/PSDRF_extract/excel/inventaires/157-Forêt d'Offendorf.xlsx" ,
  # "data/PSDRF_extract/excel/inventaires/144-Massif du Pibeste.xlsx",
  # "data/PSDRF_extract/excel/inventaires/188-LesSauvages.xlsx",
  # "data/PSDRF_extract/excel/inventaires/131-Rhinwald.xlsx"
  #"data/PSDRF_extract/excel/inventaires/76-Dame Blanche.xlsx"
)
psdrf_Xls2Rdata(repPSDRF, files_list)

# -- job 3 : vérification des données d'inventaire
psdrf_Verif(repPSDRF) 
# vérifier que dans ballon comtois : 
# - erreur placette 6604 (génère ligne vide) bien détectée. précision : 2 données arbres pour le cycle 2 dans la feuille Arbres mais pas de données pour le cycle 2 notée dans la feuille Placettes
# - incohérence sur les essences détectée dans la table EssReg bien réelle (+ changer CodeEssence en EssReg lorsque nécessaire)
# - tester les cohérences sur AccD

# -- job 4 : calcul des résultats par arbre
psdrf_Calculs(repPSDRF) # 3 et 188 : "Error in eval(lhs, parent, parent) : objet 'CodeEcologie' introuvable"

# -- job 5 : agrégation des résultats par placettes
load("tables/psdrf_tables_livret.Rdata")
TabCombi <- build_combination_table(tables_list[c(1,21,26,51)])
psdrf_AgregArbres(repPSDRF, TabCombi)

# -- job 6 : agrégation des résultats par dispositif
results_by_stand_to_get <- data.frame(
  V1 = "Disp",
  V2 = NA,
  V3 = NA,
  V4 = NA,
  V5 = NA,
  V6 = NA,
  V7 = NA,
  V8 = NA,
  V9 = NA,
  stringsAsFactors = F
)

# lancement # TODO : supprimer le message de jonction lors de l'exécution de afi_AgregArbres
psdrf_AgregPlacettes(
  repPSDRF, results_by_stand_to_get
) # warning message : lorsqu'on mélange 131 et 1 par exemple, la fonction qt revoie des NA (notamment pour les variables "Acct...") car mélange de cycles

# -- job 7 : édition du livret d'analyse
psdrf_EditCarnet(repPSDRF)
# test sans groupe et sans état de conservation : dispositifs 131 et 157 ne fonctionnent pas. Dispositif 35 bug à la fin
# test avec groupes (2 max) à faire
# test avec état de conservation à faire

# -- job 8 : édition du classeur de résultats
psdrf_Tables2Xls(repPSDRF)

# -- job 9 : édition des résultats au format SIG
psdrf_ShapesPlac(repPSDRF)

# -- job 10 : édition du classeur de remesure
psdrf_ClasseurRem(repPSDRF)

# -- job 11 : édition des fiches de remesure
psdrf_EditFichesRem(repPSDRF) # erreur au 23, 144. Erreurs vues par VD. A trouver par EC
##### /\ #####

# -- job 12 : édition des plans des arbres par placettes
psdrf_EditPlansArbres(repPSDRF) # erreur au 3 car pas de DateFin
##### /\ #####