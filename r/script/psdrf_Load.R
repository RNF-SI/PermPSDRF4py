##### use package PermPSDRF with ui #####
#Jobs 1
source(file.path("scripts/gf1_Xls2Rdata.R"), encoding = 'UTF-8', echo=TRUE)

#Jobs 2
# test_FILE1 <- file.path(test_rep,"out/job1/gfDonneesBrutes.RData")
source(file.path("scripts/gf2_Verif.R"), encoding = 'UTF-8', echo=TRUE)

#Jobs 3
# test_FILE1 <- file.path(test_rep,"out/job1/gfDonneesBrutes.RData")
source(file.path("scripts/gf3_Calculs.R"), encoding = 'UTF-8', echo=TRUE)

#Jobs 4
# test_FILE1 <- file.path(test_rep,"out/job1/gfDonneesBrutes.RData")
# test_FILE3 <- file.path(test_rep,"out/job3/gfTablesBrutes.RData")
source(file.path("scripts/gf4_AgregArbres.R"), encoding = 'UTF-8', echo=TRUE)

#Jobs 5
# test_FILE1 <- file.path("out/job1/gfDonneesBrutes.RData")
# test_FILE3 <- file.path("out/job3/gfTablesBrutes.RData")
# test_FILE4 <- file.path("out/job4/gfTablesElaboreesPlac.RData")
source(file.path("scripts/gf5_AgregPlacettes.R"), encoding = 'UTF-8', echo=TRUE)

#Jobs 6 NON PRIORITAIRE
file <- paste0(test_rep,"/gfTablesElaboreesPlac.RData")
file <- "D:/Devrep/Placette/114/Out/job4/gfTablesElaboreesPlac.RData" #fichier vide
file <- "D:/Devrep/Placette/115/Out/job4/gfTablesElaboreesPlac.RData"

load(file)
##for (i in 1:length(TabPla)) {assign(names(TabPla)[i],TabPla[[i]])} # permet de sortir
# les tables placettes de la liste TabPla dans
# laquelle elles sont sauvegardées
source(file.path("scripts/gf6_Typologie.R"), encoding = 'UTF-8', echo=TRUE)

#Jobs 7
# test_FILE1 <- file.path(test_rep,"out/job1/gfDonneesBrutes.RData")
# test_FILE4 <- file.path(test_rep,"out/job4/gfTablesElaboreesPlac.RData")
source(file.path("scripts/gf7_ShapesPlac.R"), encoding = 'UTF-8', echo=TRUE)
# N.B : lignes 371 à 379 modifiées dans le job

#Jobs 8
# Rqe VD-MAJ2 : point important à ajuster : lancer les jobs avec repGF ou file1, etc. ?
# Voir avec P.Barbedor. (+ que vaut getwd() si lancement depuis la plate-forme ?)
# => Il faut éviter les changements de répertoire => fonctionner avec les files
# test_FILE <- file.path(test_rep,"out/job1/gfDonneesBrutes.RData")
source(file.path("scripts/gf8_EditPlanArbres.R"), encoding = 'UTF-8', echo = TRUE)
# N.B : lignes 19 et 20 modifiées dans le job
# N.B : argument app_path en entrée de fonction changé en repGF

#Jobs 9
# test_FILE <- file.path(test_rep,"out/job1/gfDonneesBrutes.RData")
source(file.path("scripts/gf9_EditFichesRem.R"), encoding = 'UTF-8', echo=TRUE)
# N.B : lignes 23, 34 et 82 à 80, 93 modifiées dans le job
# N.B : argument app_path en entrée de fonction changé en repGF

#Jobs 10
Sys.setenv(R_ZIPCMD= "C:/Rtools/bin/zip")

# test_FILE1 <- file.path(test_rep,"out/job1/gfDonneesBrutes.RData")
# test_FILE4 <- file.path(test_rep,"out/job4/gfTablesElaboreesPlac.RData")
# test_FILE5 <- file.path(test_rep,"out/job5/gfTablesElaborees.RData")
source(file.path("scripts/gf10_Tables2Xls.R"), encoding = 'UTF-8', echo=TRUE)


# install
#devtools::install_github(c('yihui/tinytex', 'rstudio/rmarkdown'))
#tinytex::install_tinytex()
#tlmgr_install("babel")
#tlmgr_install("ec")

#library(tinytex)
#tlmgr_search('/framed.sty')  # search for framed.sty
#tlmgr_install('framed')      # install the framed package
#tlmgr_update()

#Jobs 11 :
# test_FILE1 <- file.path(test_rep,"out/job1/gfDonneesBrutes.RData")
# test_FILE3 <- file.path(test_rep,"out/job3/gfTablesBrutes.RData")
# test_FILE4 <- file.path(test_rep,"out/job4/gfTablesElaboreesPlac.RData")
# test_FILE5 <- file.path(test_rep,"out/job5/gfTablesElaborees.RData")
source(file.path("scripts/gf11_EditCarnet.R"), encoding = 'UTF-8', echo=TRUE)


#Jobs 12
# test_FILE <- paste0(test_rep,"/gfDonneesBrutes.RData")
source(file.path("scripts/gf12_ClasseurRem.R"), encoding = 'UTF-8', echo=TRUE)


##### use package PermPSDRF with ui #####
# ----- Librairies nécessaires à l'utilisation de PermPSDRF
# Cas particulier : première utilisation - désactiver commentaire de la ligne 4
# pour installer le package "easypackages"
# install.packages("easypackages")

# Installation/Activation des packages nécessaires
library(easypackages)
# TODO : vérifier la liste des packages nécessaires - utiliser package pacman ?
packages(
  "broom", "dichromat", "doBy", "dplyr", "fmsb",
  "ggmap", "ggplot2", "ggsn", "ggthemes", "grid",
  "gridExtra", "gtable", "gtools", "gWidgets2",
  "gWidgets2tcltk", "knitr", "maptools", "openxlsx",
  "raster", "reshape2", "rgdal", "rgeos", "RgoogleMaps",
  "rlang", "rmarkdown", "scales", "stringi", "stringr",
  "tcltk", "tidyr", "tools", "xtable"
)
library(PermPSDRF)

# Commande pour paramétrage windows (Eugénie)
Sys.getlocale()
Sys.setlocale(category = "LC_ALL", locale = "fr_FR.UTF-8")
Sys.getlocale()

# Sys.getenv("LANG")
# localeToCharset()
# Sys.getlocale()
# Sys.getlocale(category = "LC_ALL")

# ----- Lancement de l'interface de traitement des données d'inventaire ----- #
Interface_Traitement()

# ----- Choix d'un répertoire de travail ----- #
repPSDRF <-
  tk_choose.dir(
    default = getwd(),
    caption="Choix du répertoire de travail"
    )


psdrf_Extract(repPSDRF)
psdrf_EditSuivi(repPSDRF)


library(xtable)
library(reshape2)
# library(plyr)
b <- c("doBy","stringr","tcltk","openxlsx","rmarkdown","tools","dplyr",
       "gWidgets2","gWidgets2tcltk","reshape2","rgdal","knitr",
       "ggplot2","grid","tidyr","xtable","rgeos","gridExtra",
       "ggmap","ggsn","scales","rlang","broom","scales","doBy",
       "grid","gridExtra","maptools","rgdal","raster","tcltk",
       "gWidgets2","gWidgets2tcltk","rgeos","RgoogleMaps","tools",
       "stringr","stringi","ggmap","dplyr","gtools","ggthemes","broom",
       "gtable","ggplot2","dichromat","PermPSDRF","gWidgets2","gWidgets2tcltk","fmsb")
a <- sort(unique(c("doBy","stringr","tcltk","openxlsx","rmarkdown","tools","dplyr",
  "gWidgets2","gWidgets2tcltk","reshape2","rgdal","knitr",
  "ggplot2","grid","tidyr","xtable","rgeos","gridExtra",
  "ggmap","ggsn","scales","rlang","broom","scales","doBy",
  "grid","gridExtra","maptools","rgdal","raster","tcltk",
  "gWidgets2","gWidgets2tcltk","rgeos","RgoogleMaps","tools",
  "stringr","stringi","ggmap","dplyr","gtools","ggthemes","broom",
  "gtable","ggplot2","dichromat","PermPSDRF","gWidgets2","gWidgets2tcltk","fmsb")))

# Attention encodageSys.getenv()
Sys.getlocale()
print("é")
