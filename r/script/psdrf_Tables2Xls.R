##### fonction de construction des choix d'agrégation #####
get_labels <- function(
  results_by_plots = NULL, 
  results_by_groups = NULL
) {
  # -- set up
  groupes <- c(
    "Pla", "Disp", "Strate", "Habitat", "Station", 
    "Typologie", "Groupe", "Groupe1", "Groupe2", 
    "Gestion", "Date_Intervention"
  )
  
  populations <- c(
    "Tot", "Fpied", "Rege", "Taillis", "Den", "Per", 
    "Codes", 
    "BM", "BMS", "BMP", 
    "Exploit", "PFutaie"
  )
  
  Caracteristiques <- c(
    "", "Essence", "EssReg", "EssRegPar", "Cat", "Classe", 
    "StadeD", "StadeE", "Type", "CodeEcolo", "Coupe"
  )
  
  results_tables_names <- c(
    names(results_by_groups), 
    names(results_by_plots)
  ) # anciennement results_tables = NameTableaux
  results_tables <<- c(results_by_groups, results_by_plots) 
  
  Nomenclature <- data.frame(
    Pattern = c(
      "", "Essence", "EssReg", "EssRegPar", "Cat", "Classe", 
      "StadeD", "StadeE", "Type", "Coupe", 
      "CodeEcolo", "CodeSanit", 
      # "Eco", "Dendro", 
      "Tot", "Fpied", 
      # "Ecolo", "EcoloTaillis", 
      "Den", "Per", 
      "Exploit",
      "Taillis", "Rege", 
      "Codes", 
      "BM", "BMS", "BMP", 
      "Pla", "Disp", "Strate", "Habitat", "Station", 
      "Typologie", "Groupe", "Groupe1", "Groupe2", 
      "Gestion", "Date_Intervention"), 
    Print = c(
      "sans caract\u00E9ristiques", 
      "par essences", 
      "par regroupements d'essences", 
      "par regroupements d'essences particuli\u00E8res", 
      "par cat\u00E9gories de bois", 
      "par classes de diam\u00E8tre", 
      "par stades de pourriture", "par stades d'\u00E9corce", 
      "par types de bois mort sur pied", 
      "par statut 'Exploit\u00E9/Disparu ou Passage \u00E0 la futaie/Apparu'", 
      "par dendomicrohabitats", "par \u00E8tat sanitaire", 
      "toutes tiges confondues", "des tiges de franc-pied", 
      "de pr\u00E9comptables de franc-pied", "de perches de franc-pied", 
      "d'arbres exploités",
      "de taillis", "de r\u00E9g\u00E9n\u00E9ration", 
      "nombre de microhabitats", 
      "de bois mort total", "de bois mort au sol", "de bois mort sur pied", 
      "par placettes", "par dispositifs", "par strates", "par habitats", "par stations", 
      "par typologies", "par groupes", "par groupes 1", "par groupes 2", 
      "par statuts de gestion", "par dates de derni\u00E8re intervention"
    ), 
    stringsAsFactors = F
  )
  
  
  # -- préparation des choix de tables possibles
  labels <- c() # Descriptif anciennement
  tables <- c() # SavAgreg anciennement
  
  # for (agreg in ListNom) { # name = agreg anciennement
  for (i in 1:length(results_tables)) {
    # initialisation
    name <- names(results_tables)[i]
    df <- results_tables[[i]]
    
    if (dim(df)[1] > 0) {
      splitted_table_name <- split_table_name(name, populations, groupes)
      # get results
      pop_str <- splitted_table_name[[1]]
      group_str <- splitted_table_name[[2]]
      caract_str <- splitted_table_name[[3]]
      
      # define caract, pop, group
      caract <- 
        Nomenclature %>% 
        filter(Pattern %in% caract_str) %>% 
        select(paste0("Print")) %>% 
        unlist() %>% 
        unname()
      pop <- 
        Nomenclature %>% 
        filter(Pattern %in% pop_str) %>% 
        select(paste0("Print")) %>% 
        unlist() %>% 
        unname()
      group <- 
        Nomenclature %>% 
        filter(Pattern %in% group_str) %>% 
        select(paste0("Print")) %>% 
        unlist() %>% 
        unname()
      
      # appels de la fonction wrap_string
      group <- wrap_string(group)
      pop <- wrap_string(pop)
      caract <- wrap_string(caract)
      
      # label final
      labels <- c(
        labels, 
        paste0(
          "R\u00E9sultats ", 
          group, 
          " des donn\u00E9es ", 
          pop, 
          " agr\u00E9g\u00E9es ", 
          caract
        )
      )
      
      # sauvegarde de la table
      tables <- c(tables, name)
    }
  }
  # labels2 <- unique(labels)
  labels <- str_wrap(labels, width = 100)
  
  # -- retour de la fonction get_label
  return(list(tables, labels))
}

##### fonction de construction de l'interface #####
build_ui_excel_results <- function(labels) {
  # -- initialisation
  # UI fonts
  font1 <- c("bold", "chocolate4")
  names(font1) <- c("weight", "color")
  
  font2 <- c("normal", "violetred4")
  names(font2) <- c("weight", "color")
  
  # -- création des cadres principaux de l'interface
  # fenêtre principale
  main_title <- "Choix des agr\u00E9gations \u00E0 \u00E9diter sous excel :"
  
  ui <- gwindow(main_title, visible = FALSE, width = 700, height = 500)
  
  # fenêtre pour le bois vivant
  group <- ggroup(container = ui, horizontal = F, use.scrollwindow = T)
  layout <- glayout(container = group, horizontal = F, use.scrollwindow = T)
  
  # -- création des groupes de l'interface
  plot_label <- "R\u00E9sultats par placettes"
  # ---- arbres vivants ----
  living_tree_title <-  "Arbres vivants :"
  
  # tous les arbres vivants
  all_living_tree_title <- "Toutes tiges confondues"
  all_living_tree_checkgroup <- create_checkboxgroup(
    all_living_tree_title, labels, layout, plot_label
  )
  
  # tiges de franc-pied
  all_free_tree_title <- "Tiges de franc-pied"
  all_free_tree_checkgroup <- create_checkboxgroup(
    all_free_tree_title, labels, layout, plot_label
    )
  
  # précomptables de franc-pied
  growing_stock_tree_title <- "Pr\u00E9comptables de franc-pied"
  growing_stock_tree_checkgroup <- create_checkboxgroup(
    growing_stock_tree_title, labels, layout, plot_label
    )
  
  # perches de franc-pied
  pole_title <-  "Perches de franc-pied"
  pole_checkgroup <- create_checkboxgroup(
    pole_title, labels, layout, plot_label
    )
  
  # taillis
  taillis_title <-  "Taillis"
  taillis_checkgroup <- create_checkboxgroup(
    taillis_title, labels, layout, plot_label
    )
  # ----- / \ -----
  
  # ---- régénération ----
  all_regeneration_title <- "R\u00E9g\u00E9n\u00E9ration"
  all_regeneration_checkgroup <- create_checkboxgroup(
    all_regeneration_title, labels, layout, plot_label
    )
  # ----- / \ -----
  
  # ---- bois mort ----
  deadwood_title <- "Bois mort :"
  
  # bois mort total
  all_deadwood_title <- "Bois mort total"
  all_deadwood_checkgroup <- create_checkboxgroup(
    all_deadwood_title, labels, layout, plot_label
    )
  
  # bois mort au sol
  fallen_deadwood_title <- "Bois mort au sol"
  fallen_deadwood_checkgroup <- create_checkboxgroup(
    fallen_deadwood_title, labels, layout, plot_label
    )
  
  # bois mort sur pied
  standing_deadwood_title <- "Bois mort sur pied"
  standing_deadwood_checkgroup <- create_checkboxgroup(
    standing_deadwood_title, labels, layout, plot_label
    )
  # ----- / \ -----
  
  # ---- par placette ----
  plot_title <- "R\u00E9sultats par placettes"
  plot_checkgroup <- create_checkboxgroup(
    plot_title, labels, layout, plot_label
    )
  # ----- / \ -----
  
  # -- remplissage du layout
  layout[1, 1] <- living_tree_title
  layout[2, 1] <- all_living_tree_title
  layout[3, 1] <- all_living_tree_checkgroup
  layout[4, 1] <- all_free_tree_title
  layout[5, 1] <- all_free_tree_checkgroup
  layout[6, 1] <- growing_stock_tree_title
  layout[7, 1] <- growing_stock_tree_checkgroup
  layout[8, 1] <- pole_title
  layout[9, 1] <- pole_checkgroup
  layout[10, 1] <- taillis_title
  layout[11, 1] <- taillis_checkgroup
  
  layout[12, 1] <- all_regeneration_title 
  layout[13, 1] <- all_regeneration_checkgroup
  
  layout[14, 1] <- deadwood_title
  layout[15, 1] <- all_deadwood_title
  layout[16, 1] <- all_deadwood_checkgroup
  layout[17, 1] <- fallen_deadwood_title
  layout[18, 1] <- fallen_deadwood_checkgroup
  layout[19, 1] <- standing_deadwood_title
  layout[20, 1] <- standing_deadwood_checkgroup
  
  layout[21, 1] <- plot_title
  layout[22, 1] <- plot_checkgroup
  
  # -- application des styles
  titles_layout_num <- c(1,12, 14, 21)
  for (l in titles_layout_num) {
    font(layout[l, 1]) <- font1
  }
  
  layout_num <- c(2, 4, 6, 8, 10, 12, 15, 17, 19, 21)
  for (l in layout_num) {
    font(layout[l, 1]) <- font2
  }
  # --- #
  # Fin de la construction de la fenêtre de dialogue - Définition de la fonction attribuée au bouton OK
  # --- #
  
  # -- set window visible
  visible(ui) <- TRUE
  
  # -- retour de la fonction build_ui_excel_results
  return(list(ui, group, layout))
}

##### fonction pour découper les noms de tables (cf 2/) #####
split_table_name <- function(name, pop_vect, group_vect) {
  # name <- "afiDispFpied_EssenceCat" # debug
  # agregSav <- name
  
  name_str <- gsub("psdrf", "", name) # name_str = agreg
  name_str <- gsub("EssReg", "Essreg", name_str)
  name_str <- gsub("StadeD", "Staded", name_str)
  name_str <- gsub("StadeE", "Stadee", name_str)
  name_str <- gsub("CodeEcolo", "Codeecolo", name_str)
  name_str <- gsub("PFutaie", "Pfutaie", name_str)
  name_str <- gsub("BMS", "Bms", name_str)
  name_str <- gsub("BMP", "Bmp", name_str)
  name_str <- gsub("BM", "Bm", name_str)
  
  # split du nom
  splitted_name <- unlist( str_split(name_str, "_") ) # importer uniquement la fonction str_split du package stringr
  splitted_name <- gsub('([[:upper:]])', ' \\1', splitted_name)
  splitted_name <- str_split(splitted_name, " ")
  
  # caractéristique(s) contenues dans la table
  caract_str <- unlist(splitted_name[2])
  
  if (length(caract_str) > 1) { # sécurité pour supprimer les vides inutiles
    caract_str <- caract_str[!caract_str %in% ""]
  }
  # caract_str <- str_replace(caract_str, "Essregpar", "EssRegPar")
  caract_str <- gsub("Essreg", "EssReg", caract_str) # caract_str = Caract dans précédente version
  caract_str <- gsub("Staded", "StadeD", caract_str)
  caract_str <- gsub("Stadee", "StadeE", caract_str)
  caract_str <- gsub("Codeecolo", "CodeEcolo", caract_str)
  
  group_str <- unlist(splitted_name[1]) # group_str = AgregTab anciennement
  # remise en forme des intitulés de bois mort
  group_str <- gsub("Bms", "BMS", group_str)
  group_str <- gsub("Bmp", "BMP", group_str)
  group_str <- gsub("Bm", "BM", group_str)
  # remise en forme de l'intitulé pour le passage à la futaie
  group_str <- gsub("Pfutaie", "PFutaie", group_str)
  
  # final strings
  pop_str <- pop_vect[pop_vect %in% group_str]
  group_str <- group_vect[group_vect %in% group_str] # groupes = AgregBase anciennement
  # agreg <- agregSav
  
  
  # retour de la fonction split_table_name
  return(list(pop_str, group_str, caract_str))
}

##### fonction de mise en forme des intitulés (cf 2/) #####
wrap_string <- function(string_list) {
  conj_str <-  " et "
  nb_string <- length(string_list)
  
  if (nb_string > 1) {
    string <- paste0(
      paste0(string_list[1:(nb_string - 1)], collapse = ", "), 
      conj_str, 
      string_list[nb_string]
    )
  } else {
    string <- string_list
  }
  
  # retour de la fonction wrap_string
  return(string)
}

##### fonction de création d'un checkboxgroup (cf 3/) #####
create_checkboxgroup <- function(
  string_to_look_for = NULL, 
  vector_to_search = NULL, 
  layout = NULL, 
  special_string = NULL,
  vector_to_display = vector_to_search,
  horizontal_display = FALSE
) {
  # get string position(s) among vector_to_search
  if (is.null(special_string) || string_to_look_for == special_string) {
    pos <- which(str_detect(vector_to_search, string_to_look_for)) 
  } else {
    pop <- tolower(string_to_look_for)
    pos <- which(str_detect(vector_to_search, pop) & !str_detect(vector_to_search, special_string))
  }
  
  # get matching elements to display in checkboxgroup
  results_to_edit <- vector_to_display[ unique(pos) ]
  if (length(results_to_edit) > 0) {
    checkgroup <- gcheckboxgroup(
      results_to_edit, 
      container = layout, 
      horizontal = horizontal_display, visible = F
    )
  } else {
    checkgroup <- glabel(
      "Pas d'agr\u00E9gation disponible", 
      container = layout
    )
  }
  # layout[num_layout + 1, 1] <- checkgroup
  
  # -- retour de la fonction create_checkboxgroup
  return(checkgroup)
}

##### fonction pour créer un sommaire dans le classeur excel #####
create_summary <- function(
  wb, tables_selected, summary_df, 
  style_1, style_2, style_3, style_4
) {
  summary_sheet <-  "Sommaire"
  summary_title <-  "Sommaire des agr\u00E9gations contenues dans le classeur"
  
  # ajout de la feuille du sommaire
  addWorksheet(wb, summary_sheet)
  
  # titre
  writeData(
    wb, 
    summary_sheet, 
    summary_title, 
    startRow = 1, startCol = 2
  )
  
  # ajout du style du titre
  addStyle(
    wb, 
    sheet = summary_sheet, 
    style_1, rows = 1, cols = 2
  )
  
  count = 6 # Ex1
  # count = 7 # Ex2
  rowSubTitle <- c()
  rowStyle2 <- c()
  rowStyle3 <- c()
  rowSpace <- c()
  for (k in 1:length(tables_selected)) {
    # écriture des données
    # ---- écriture du nom des df
    writeData(
      wb, 
      summary_sheet, 
      names(tables_selected)[k], 
      startRow = count, startCol = 2
    )
    # ----- écriture du label + numéro de la feuille correspondants
    writeData(
      wb, 
      summary_sheet, 
      summary_df[summary_df$table %in% tables_selected[[k]], ], 
      startRow = count + 1, colNames = T
    )
    # ----- compte les lignes
    rowSubTitle <- c(rowSubTitle, count)
    rowStyle2 <- c(rowStyle2, count + 1) # Ex1
    rowStyle3 <- c(rowStyle3, (count + 2):(count + 1 + length(tables_selected[[k]]))) # Ex1
    rowSpace <- c(rowSpace, count + 1 + length(tables_selected[[k]]) + 1) # Ex1
    count = count + 1 + (length(tables_selected[[k]]) + 2) # Ex1
  }
  
  # ajout des styles
  addStyle(
    wb, sheet = "Sommaire", 
    style_2, rows = rowStyle2, cols = 1:3, gridExpand = T
  )
  addStyle(
    wb, 
    sheet = summary_sheet, 
    style_3, rows = rowStyle3, cols = 1:3, gridExpand = T
  )
  addStyle(
    wb, 
    sheet = summary_sheet, 
    style_4, rows = rowSubTitle, cols = 2, gridExpand = T
  )
  removeColWidths(
    wb, sheet = summary_sheet, cols = 1:3
  )
  # removeRowHeights(wb, sheet = "Sommaire", rows = c(1, 1:(length(unlist(ListAgreg))+7)+6))
  removeRowHeights(
    wb, 
    sheet = summary_sheet, 
    rows = sort(min(rowSubTitle):max(rowStyle3))
  )
  setColWidths(
    wb, 
    sheet = summary_sheet, 
    cols = 1:3, widths = c("auto", 60, 20)
  )
  setRowHeights(
    wb, 
    sheet = summary_sheet, 
    rows = rowStyle3, heights = 90
  )
  
  # retour de la fonction create_summary
  return(wb)
}

#####/\#####

#' Export des tables elaborees au format xlsx.
#' @description Edite un choix de tables de résultats dans un classeur Excel au format xlsx.
#'
#' @param repPSDRF = répertoire de travail
#'
#' @author Bruciamacchie Max, Demets Valentin
#' 
#' @importFrom stringr str_split
#' @importFrom stringr str_wrap
#' @importFrom gWidgets2 font<-
#' @importFrom stringr str_detect
#' @importFrom gWidgets2 gcheckboxgroup
#' @importFrom stringr str_wrap
#' 
#' @export

psdrf_Tables2Xls <- function(repPSDRF) {
  # -- définition nulle des variables utilisées
  objects <- c(
    "Cat", "Dictionary_DF", "Dispositifs", "Emplacement", 
    "NumDisp", "psdrfDispFpied", "Tableaux", 
    "Trans_Essences", "Trans_Sheets"
  )
  create_null(objects)
  
  ##### 1/ Initialisation #####
  # -- choix du répertoire de travail
  setwd(repPSDRF)
  
  # --- chargement des données
  load("tables/psdrfCodes.Rdata")
  load("tables/psdrfTablesElaborees.Rdata")
  
  # -- chargement des tables élaborées par placettes
  arch1 <- paste0(repPSDRF, "/tables/psdrfTablesElaboreesPlac.Rdata")
  # -- chargement des tables élaborées par ensemble(s)
  arch2 <- paste0(repPSDRF, "/tables/psdrfTablesElaborees.Rdata")
  
  # -- list des tables pour le choix du dispositif/pour le calcul du dernier cycle/ à filtrer
  load(arch1)
  df_list <- load(arch2)
  
  # -- choix du dispositif
  # initialisation
  check_all_msg <- "Editer les r\u00E9sultats pour tous les dispositifs"
  disp_list <- choose_disp(df_list, Dispositifs, check_all_msg) # TODO : laisser le choix du dispositif ?(même si déjà fait au job4)
  last_cycle <- get_last_cycle(df_list, disp_list)
  
  # -- filtre des tables d'inventaire en fonction des numéros de dispositif sélectionnés
  # Placettes,IdArbres,ValArbres,PCQM,Reges,Transect,BMSsup30,Reperes,Cycles
  tables <- c("TabPla", "Tableaux")
  filter_by_disp(tables, disp_list, last_cycle)
  ##### / \ #####
  
  
  ##### 2/ construction des choix d'agrégation (labels) possibles #####
  labels_and_tables <- get_labels(TabPla, Tableaux)
  tables <- labels_and_tables[[1]]
  labels <- labels_and_tables[[2]]
  ##### / \ #####

  
  ##### 3/ Construction de l'interface (disposition des labels) #####
  ui_elements <- build_ui_excel_results(labels)
  ui <- ui_elements[[1]]
  # GroupT <- ui_elements[[2]]
  ui_layout <- ui_elements[[3]]
  
  ##### 4/ Construction de l'interface (bouton "Ok" qui permettra l'édition des résultats) #####
  gbutton(
    text = "Ok", container = ui$children[[1]], 
    handler = function(h, ...) {
      
      # ----- A/ récupération des choix faits dans l'interface -----
      visible(ui) <- FALSE
      
      # --initialisation
      labels_selected <- c() # ListDescriptif anciennement
      tables_selected <- c() # ListAgreg anciennement
      
      # -- liste des éléments sélectionnés
      # TODO : retrieve group from GroupT ?
      # labels des tables sélectionnées
      labels_selected <- list(
        svalue(ui_layout[3, 1]),#all_living_tree_checkgroup
        svalue(ui_layout[5, 1]),# all_free_tree_checkgroup
        svalue(ui_layout[7, 1]), # growing_stock_tree_checkgroup
        svalue(ui_layout[9, 1]), # pole_checkgroup
        svalue(ui_layout[11, 1]), # taillis_checkgroup
        svalue(ui_layout[13, 1]), # all_regeneration_checkgroup
        svalue(ui_layout[16, 1]), # all_deadwood_checkgroup
        svalue(ui_layout[18, 1]), # fallen_deadwood_checkgroup
        svalue(ui_layout[20, 1]), # standing_deadwood_checkgroup
        svalue(ui_layout[22, 1]) # plot_checkgroup
      )
      
      # liste des tables sélectionnées
      tables_selected <- list(
        tables[which(labels %in% svalue(ui_layout[3, 1]))], 
        tables[which(labels %in% svalue(ui_layout[5, 1]))], 
        tables[which(labels %in% svalue(ui_layout[7, 1]))], 
        tables[which(labels %in% svalue(ui_layout[9, 1]))], 
        tables[which(labels %in% svalue(ui_layout[11, 1]))], 
        tables[which(labels %in% svalue(ui_layout[13, 1]))], 
        tables[which(labels %in% svalue(ui_layout[16, 1]))], 
        tables[which(labels %in% svalue(ui_layout[18, 1]))], 
        tables[which(labels %in% svalue(ui_layout[20, 1]))],
        tables[which(labels %in% svalue(ui_layout[22, 1]))]
      )
      
      # TODO : rajouter les populations de régénération, passage à la futaie et exploit + nbre DMH
       names(tables_selected) <- c(
         "Toutes tiges confondues",
          "Tiges de franc-pied",  
          "Pr\u00E9comptables de franc-pied", 
          "Perches de franc-pied", 
          "Taillis", 
          "R\u00E9g\u00E9n\u00E9ration", 
          "Bois mort total", 
          "Bois mort au sol", 
          "Bois mort sur pied", 
          "R\u00E9sultats par placettes"
        )
     
       
      # suppression des tables/labels vides
      # ----- position
      pos <- which(labels_selected == "Pas d'agr\u00E9gation disponible")
      
      for (k in 1:length(labels_selected)) {
        if (length(labels_selected[[k]]) == 0) {
          pos <- unique(c(pos, k))
        }
      }
      
      # ----- suppression
      if (length(pos) > 0) {
        labels_selected <- labels_selected[-pos]
        tables_selected <- tables_selected[-pos]
      }
      # ----- / \ ----- #
      
      
      # ----- B/ édition d'un classeur de résultat -----
      # results_tables object :
      results_tables <- get("results_tables", envir = -1)
      
      # -- construction du sommaire (1ère feuille du classeur)
      summary_df <- data.frame(
        table = unlist(tables_selected), 
        labels = str_wrap(unlist(labels_selected), width = 100), 
        feuille = paste0("Feuil", 1:length(unlist(tables_selected))), 
        stringsAsFactors = F
      )
      
      # -- styles de cellule
      Style1 <- createStyle(
        fontName = "Arial", fontColour = "black", border = "TopBottomLeftRight", 
        fgFill = "gray80", textDecoration = "bold", wrapText = F, valign = "center", halign = "center", 
        textRotation = 0
      ) #
      Style2 <- createStyle(
        fontName = "Arial", border = "TopBottomLeftRight", 
        fgFill = "mediumaquamarine", textDecoration = "bold", wrapText = T, valign = "center", halign = "center", 
        textRotation = 0
      ) #
      Style3 <- createStyle(
        fontName = "Arial", wrapText = T, valign = "center", halign = "center"
      )
      StyleSubTitle <- createStyle(
        fontName = "Arial", fontColour = "royalblue4", textDecoration = "bold", 
        wrapText = F, valign = "center", halign = "center"
      )
      
      # -- écriture du classeur : 2 formes -> 1 par dispositif ou 1 unique
      answ <- tk_messageBox(
        type = "yesno", 
        message = "Editer un classeur de r\u00E9sultat rassemblant tous les dispositifs ?\n\n(si non : un classeur sera \u00E9dit\u00E9 par dispositif)"
      )
      if (answ == "yes") {
        disp_2_edit <- "all_num"
      } else {
        disp_2_edit <- disp_list
      }
      
      for (disp in disp_2_edit) {
        # disp <- disp_2_edit[1] # debug
        if (answ == "yes") {
          disp_num <- as.numeric(str_sub(disp_list, 1, str_locate(disp_list, "-")[, 1] - 1))
          disp_name <- "Resultats_BasePSDRF"
        } else {
          disp_num <- as.numeric(str_sub(disp, 1, str_locate(disp, "-")[, 1] - 1))
          disp_name <- str_sub(disp, str_locate(disp, "-")[, 2] + 1, -1)
        }
        disp_name <- clean_names(disp_name)
        
        # création du classeur
        wb <- createWorkbook()
        wb <- create_summary(wb, tables_selected, summary_df, Style1, Style2, Style3, StyleSubTitle)
        
        # setRowHeights(wb, sheet = "Sommaire", rows = rowSpace, heights = 40)
        for (i in 1:length(unlist(tables_selected))) {
          # i = 1 # debug
          print(i)
          df_name <- unlist(tables_selected)[i]
          table_pos <- match(df_name, names(results_tables))
          df <- results_tables[[table_pos]] %>% filter(NumDisp %in% disp_num)
          
          # ajout des feuilles
          addWorksheet(wb, paste0("Feuil", i))
          writeData(
            wb, 
            paste0("Feuil", i), 
            unlist(tables_selected)[i], 
            startRow = 1
          )
          writeData(
            wb, 
            paste0("Feuil", i), 
            df, 
            startRow = 3
          )
          # addFilter(wb, paste0("Feuil", i), 3, 1:dim(get(unlist(ListAgreg)[i]))[2])
          # Ajout de filtre ne semble pas fonctionner avec Excel 2003. Essayer avec versions au-dessus
        } # end of "tables_selected" loop
        
        # -- Sauvegarde du classeur excel
        # répertoire de sortie
        output_dir <- if (answ == "yes") {
          paste0("out/", disp_name, "/excel_results")
        } else {
          paste0("out/", disp_num, "-", disp_name, "/excel_results")
        }
        dir.create(output_dir, showWarnings = F, recursive = T)
        # chemin du fichier
        file_path <- file.path(output_dir, paste0(disp_name, "_tables.xlsx"))
        # sauvegarde
        saveWorkbook(wb, file_path, overwrite = T)
        
      } # end of "disp_2_edit" loop
      
      # -- message de fin
      msg <- tk_messageBox(
        type = "ok", 
        message = "Edition du/des tableur(s) de r\u00E9sultats termin\u00E9e", 
        icon = "info"
      )
    } # end of handler
  ) # end of gbutton
  
  visible(ui) <- T # affichage de l'interface
}