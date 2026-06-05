########## fonction d'import des données depuis la BD PostGre ##########

library(RPostgreSQL)
# drv <- dbDriver("PostgreSQL")
drv <- RPostgreSQL::PostgreSQL()

con <- dbConnect(
  drv,
  dbname = "geonaturedb", 
  host = "vps459801.ovh.net",
  port = 5432, 
  user = "psdrf_r",
  password = "psdrf2018"
)
# Paramètres pour lancement depuis Connections Pane in R
# library(DBI)
# con <- dbConnect(odbc::odbc(), .connection_string = "Driver={PostgreSQL Driver};Server=217.182.64.28;Port=5432;Database=geonaturedb;
#                  Uid=psdrf_r;Pwd=psdrf2018")

##### <OdbcConnection> #####
# -- establish connection and make it appear in connection pane : 
# way 1
library(DBI)
con <- dbConnect(odbc::odbc(), .connection_string = "Driver={PostgreSQL Driver};Server=217.182.64.28;Database=geonaturedb;UID=psdrf_r;PWD=psdrf2018;Port=5432;")
# way 2
con <- DBI::dbConnect(
  odbc::odbc(),
  Driver    = "PostgreSQL Driver", 
  Server    = "217.182.64.28",
  Database  = "geonaturedb",
  UID       = "psdrf_r",
  PWD       = "psdrf2018",
  Port      = 5432
)

# queries
library(dplyr)
library(dbplyr)
df2 <- 
  tbl(con, in_schema("pr_psdrf", "t_cycles")) %>% 
  head() %>% 
  as_tibble()
df <- dbReadTable(con, c("pr_psdrf.", "t_arbres"))  

dbDisconnect(con)

# ATTENTION : si espace en trop, connexion échoue !


##### <PostgreSQLConnection> #####
#  -- autre méthode - pas de connexion affichée dans le connection pane + ici on récupère des df et non des listes comme plus haut ...
con <- dbConnect(
  drv,
  dbname = "geonaturedb", 
  host = "vps459801.ovh.net",
  port = 5432, 
  user = "psdrf_r",
  password = "psdrf2018"
)

# -- queries
sort(dbListTables(con))
dbListFields(con, c("pr_psdrf", "t_arbres")) # t_arbres dans le schéma pr_psdrf
a <- dbGetQuery(con, "SELECT * FROM pr_psdrf.t_arbres")
t_arbres <- dbReadTable(con, c("pr_psdrf","t_arbres"))
########## / \ ##########



psdrf_db_connect <- function() {
  
}

# -- list of tables needed
# données admin
rm(list = ls())
load("Tables/psdrfCodes.RData")
paste0(ls(), collapse =", ")
admin_df<- "Cat, CodeDurete, CodeEcologie, CodeEcorce, CodeEssence, CodeTypoArbres, Communes, CyclesCodes, Dispositifs, EssReg, Referents, Suivi, Tarifs, Tiers"

# données d'inventaire
rm(list = ls())
load("Tables/psdrfDonneesBrutes.RData")
paste0(ls(), collapse =", ")
inv_df <- "BMSsup30, Cycles, IdArbres, PCQM, Placettes, Reges, Reperes, Transect, ValArbres"


# -- queries
# paste0(dbListTables(con), collapse = ", ")
tables <- c(
  "t_arbres", "t_arbres_mesures", "t_bm_sup_30", "t_bm_sup_30_mesures", 
  "t_categories", "t_cycles", "t_dispositifs", "t_placettes", "t_regenerations", 
  "t_regroupements_essences", "t_reperes", "t_tarifs", "t_transects", "v_arbres_geom"
  )

for (t in tables) {
  print(t)
  assign(
    t,
    dbReadTable(con, c("pr_psdrf", t))
  )
}
# t_arbres <- dbReadTable(con, c("pr_psdrf", "t_arbres"))
# TODO : une fois que la manip est en place, voir si on peut pas faire la même chose avec dbplyr ?

# -- autre méthode
library(dbplyr)
library(dplyr)
library(openxlsx)
# ----- TEST manipulation tbl_PostgreSQLConnection
# x <- tbl(con, in_schema("pr_psdrf", "t_arbres"))
# write.xlsx(x, file="test.xlsx")

tables <- c(
  "bib_essences", "cor_cycles_placettes", "cor_cycles_roles", "cor_dispositif_area",
  
  "t_arbres", "t_arbres_mesures", "t_bm_sup_30", "t_bm_sup_30_mesures", 
  "t_categories", "t_cycles", "t_dispositifs", "t_placettes", "t_regenerations", 
  "t_regroupements_essences", "t_reperes", "t_tarifs", "t_transects"
  # "v_arbres_geom" # TODO : permission denied
)

for (t in tables) {
  print(t)
  assign(
    t,
    tbl(con, in_schema("pr_psdrf", t))
  )
}


##### autre étape : reconstitution des tables d'origine
# TODO : créer une table avec tous les intitulés de table qui doivent être modifiés
df <- 
