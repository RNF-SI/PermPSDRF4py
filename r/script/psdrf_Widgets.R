##### fonction sélectionner de fichiers #####
# Fonction pour sélection de fichier :
choose_file <- function(wd, button) {
  gfile(
    text = "S\u00E9lectionner le(s) fichiers :",
    type = "open", 
    multi = T, 
    initial.dir = svalue(wd$wd),
    action = "countLines",
    handler = function(h, ...) {
      if (svalue(h$obj) != "") {
        unblockHandlers(button)
      } else {
        blockHandlers(button)
      }
    }
  )
}



#' Widget 'Choix du répertoire de travail'.
#' @description Bouton ( =  widget) permettant de sélectionner le répertoire de travail
#'
#' @param group = container du widget
#' 
#' @author Demets Valentin
#' 
#' @import dplyr
#' @import openxlsx
#' @import stringr
#' @importFrom gWidgets2 gfilebrowse
#' 
#' @export

##### fonction widgets choix du répertoire administrateur #####
set_wd_widget <- function(group) {
  # -- construction des widgets
  # en-tête
  text_title <- "Choix du r\u00E9pertoire Administrateurs\ndans la base PSDRF :"
  Layout <- glayout(container = group)
  
  # choix du répertoire
  wd <- gfilebrowse(
    text = "Choix du r\u00E9pertoire Administrateurs dans la base PSDRF :", 
    type = "selectdir", 
    initial.dir = getwd(), 
    multi = F, 
    container = Layout
  )
  Layout[1, 1] <- text_title
  Layout[1, 2] <- wd
  
  # -- retour de la fonction set_wd_widget
  return(list(wd = wd))
}


#' Widget 'Choix du répertoire de travail'.
#' @description Bouton ( =  widget) permettant de sélectionner le répertoire contenant les classeurs d'inventaire
#' 
#' @param group = container du widget
#' @param wd = répertoire de travail (Widget)
#' 
#' @author Demets Valentin
#'
#' @importFrom gWidgets2 gfilebrowse
#' @importFrom gWidgets2 unblockHandlers
#' @importFrom gWidgets2 blockHandlers
#' 
#' @export

##### fonction widgets import des données #####
import_data_widget <- function(
  group = NULL, wd = NULL
) {
  # --  construction des widgets
  # en-tête
  font2 <- c("bold","navyblue")
  names(font2) <- c("weight","color")
  text_title <- glabel(
    text = "Import des donn\u00E9es :", 
    container = group
  )
  font(text_title) <- font2
  Layout <- glayout(container = group)
  
  # widget import du classeur psdrfListes (psdrf_Codes)
  ButtonListes <- gbutton(
    text = "Importer les donn\u00E9es administrateurs",
    container = Layout,
    handler = function(h,...) {
      Listes <- choose_file(wd, ButtonListes)
      psdrf_Codes(svalue(wd$wd), Listes)
    }
  )
  
  # widget import des classeurs d'inventaire (psdrf_Xls2Radta)
  ButtonFiles <- gbutton(
    text = "Importer les donn\u00E9es d'inventaires",
    container = Layout,
    handler = function(h,...) {
      Files <- choose_file(wd)
      psdrf_Xls2Rdata(svalue(wd$wd), Files)
    }
  )
  
  # -- positionnement des widgets
  Layout[2,1:2] <- ButtonListes
  Layout[3,1:2] <- ButtonFiles
}


#' Widget 'Vérification des données'.
#' @description Bouton ( =  widget) permettant de lancer la vérification des données d'inventaire (psdrf_Verif)
#' 
#' @param group = container du widget
#' @param wd = répertoire de travail (Widget)
#' @param Import = widget servant à importer les données d'inventaire
#' 
#' @author Demets Valentin
#'
#' @importFrom gWidgets2 gcombobox
#' 
#' @export

##### fonction widgets vérification des données #####
check_data_widget <- function(
  group = NULL, wd = NULL
) {
  # -- construction des widgets
  # en-tête
  font2 <- c("bold","navyblue")
  names(font2) <- c("weight","color")
  text_title <- glabel(
    text = "Edition d'un rapport de v\u00E9rification\ndes donn\u00E9es d'inventaire :", 
    container = group
  )
  font(text_title) <- font2
  Layout <- glayout(container = group)
  
  # widget lancer la vérification
  EditVerif <- gbutton(
    "V\u00E9rification des donn\u00E9es", 
    container = Layout, 
    expand = T, 
    handler = function(h, ...) {
      psdrf_Verif( svalue(wd$wd) )
    }
  )
  
  # -- positionnement des widgets
  # Layout[1, 1:2] <- "Edition d'un rapport de v\u00E9rification\ndes donn\u00E9es d'inventaire :"
  Layout[1, 1] <- EditVerif
}


#' Widgets du bloc 'Traitement des données'.
#' @description Ensemble de boutons ( =  widgets) permettant de lancer les différentes
#' étapes de calculs des variables d'analyse (N/ha, G/ha, ...) : 'Calcul des variables
#' par arbres', 'Agrégation des résultats par placettes', 'Agrégation des résultats par
#' ensembles'.
#' 
#' @param group = container du widget
#' @param wd = répertoire de travail (Widget)
#'
#' @author Demets Valentin
#' 
#' @importFrom gWidgets2 gseparator
#' 
#' @export

##### fonction widgets traitement des données #####
process_data_widget <- function(
  group = NULL, wd = NULL
) {
  # -- construction des widgets
  # en-tête
  font2 <- c("bold","navyblue")
  names(font2) <- c("weight","color")
  text_title <- glabel(
    "Traitement des donn\u00E9es :", 
    container = group
  )
  font(text_title) <- font2
  Layout <- glayout(container = group)
  
  # widget Calcul des variables par arbres
  ExecuteCalculs <- gbutton(
    text = "Ex\u00E9cuter", 
    container = Layout, 
    handler = function(h, ...) {
      psdrf_Calculs( svalue(wd$wd) )
    }
  )
  
  # widget agrégation des résultats par placettes
  ExecuteAgregArbres <- gbutton(
    text = "Ex\u00E9cuter", 
    container = Layout, 
    handler = function(h, ...) {
      build_ui_aggregation_by_plot( svalue(wd$wd) )
    }
  )
  
  # widget agrégation des résultats par ensembles
  ExecuteAgregPlacettes <- gbutton(
    text = "Ex\u00E9cuter", 
    container = Layout, 
    handler = function(h, ...) {
      build_ui_aggregation_by_group( svalue(wd$wd) )
    }
  )
  
  # -- positionnement des widgets
  Layout[1, 1] <- "Calcul des variables par arbres :"
  Layout[1, 2] <- ExecuteCalculs
  Layout[2, 1:2] <- gseparator(horizontal = T, container = Layout)
  Layout[3, 1] <- "Agr\u00E9gation des r\u00E9sultats par placettes :"
  Layout[3, 2] <- ExecuteAgregArbres
  Layout[4, 1:2] <- gseparator(horizontal = T, container = Layout)
  Layout[5, 1] <- "Agr\u00E9gation des r\u00E9sultats par ensembles :"
  Layout[5, 2] <- ExecuteAgregPlacettes
}


#' Widgets du bloc 'Sorties'.
#' @description Ensemble de boutons ( =  widgets) permettant d'éditer les différents
#' résultats d'analyse : 'Edition d'un tableur excel contenant les résultats par
#' ensemble', 'Edition de shapes SIG contenant les résultats par placettes', 'Edition
#' d'un rapport d'analyse'.
#' 
#' @param group = container du widget
#' @param wd = répertoire de travail (Widget)
#' 
#' @author Demets Valentin
#'
#' @export

##### fonction widgets sorties des résultats #####
output_widget <- function(
  group = NULL, wd = NULL, tab = NULL
) {
  # -- construction des widgets
  # en-tête
  font2 <- c("bold","navyblue")
  names(font2) <- c("weight","color")
  text_title <- glabel(
    text = "Sorties :", 
    container = group
  )
  font(text_title) <- font2
  Layout <- glayout(container = group)
  
  # widget édition des résultats au format Excel
  EditClasseur <- gbutton(
    text = "Editer", 
    container = Layout, 
    handler = function(h, ...) {
      psdrf_Tables2Xls(svalue(wd$wd))
    }
  )
  
  # widget édition des résultats au format SIG
  EditShapes <- gbutton(
    text = "Editer", 
    container = Layout, 
    handler = function(h, ...) {
      psdrf_ShapesPlac( svalue(wd$wd) )
    }
  )
  
  # widget édition du carnet d'analyse automatique
  EditCarnet <- gbutton(
    text = "Editer", 
    container = Layout, 
    handler = function(h, ...) {
      psdrf_EditCarnet( svalue(wd$wd) )
    }
  )
  
  # -- positionnement des widgets
  if (tab == 1) {
    Layout[1, 1] <- "Edition d'un rapport d'analyse :"
    Layout[1, 2] <- EditCarnet
  } else {
    Layout[1, 1] <- "Edition d'un tableur excel contenant les r\u00E9sultats par ensembles :"
    Layout[1, 2] <- EditClasseur
    Layout[2, 1] <- "Edition de shapes SIG contenant les r\u00E9sultats par placettes :"
    Layout[2, 2] <- EditShapes
    Layout[3, 1] <- "Edition d'un rapport d'analyse :"
    Layout[3, 2] <- EditCarnet
  }
}


#' Widgets du bloc 'Outils de préparation à la remesure'.
#' @description Ensemble de boutons ( =  widgets) permettant d'éditer les différents
#' documents d'aide à la remesure : 'Ecriture de classeurs de remesure', 'Ecriture des fiches de relevés', 'Ecriture des plans d'arbres par placettes'.
#' 
#' @param group = container du widget
#' @param wd = répertoire de travail (Widget)
#'
#' @author Demets Valentin
#'
#' @export

##### fonction widgets outils de remesure #####
remeasure_tools_widget <- function(group, wd) {
  # -- construction des widgets
  # en-tête
  font2 <- c("bold","navyblue")
  names(font2) <- c("weight","color")
  text_title <- glabel(
    text = "Outils de pr\u00E9paration \u00E0 la remesure :", 
    container = group
  )
  font(text_title) <- font2
  Layout <- glayout(container = group)
  
  # widget édition des résultats au format Excel
  EditClasseurRem <- gbutton(
    text = "Editer", 
    container = Layout, 
    handler = function(h, ...) {
      psdrf_ClasseurRem( svalue(wd$wd) )
    }
  )
  
  # widget édition des résultats au format SIG
  EditFichesRem <- gbutton(
    text = "Editer", 
    container = Layout, 
    handler = function(h, ...) {
      psdrf_EditFichesRem( svalue(wd$wd) )
    }
  )
  
  # widget édition du carnet d'analyse automatique
  EditPlansArbres <- gbutton(
    text = "Editer", 
    container = Layout, 
    handler = function(h, ...) {
      psdrf_EditPlansArbres( svalue(wd$wd) )
    }
  )
  
  # -- positionnement des widgets
  Layout[1, 1] <- "Ecriture de classeurs de remesure (terrain) :"
  Layout[1, 2] <- EditClasseurRem
  Layout[2, 1] <- "Ecriture des fiches de relev\u00E9s (.pdf) :"
  Layout[2, 2] <- EditFichesRem
  Layout[3, 1] <- "Ecriture des plans d'arbres par placettes\n(aide \u00E0 la localisation des placettes) :"
  Layout[3, 2] <- EditPlansArbres
}


##### fonction de création d'une interface pour le choix des caractéristiques #####
create_choosing_caract_ui <- function(
  group_combination = NULL,
  ui_title = NULL
) {
  # -- define group_list
  group_list <- unique(group_combination$variable)
  
  # ---------- Choix des ensembles sur lesquels faire l'analyse (reprend l'interface)
  # Création Fenêtre :
  font3 <- c("bold", "forestgreen")
  names(font3) <- c("weight", "color")
  
  # create window
  ui <- gwindow(
    title = ui_title, 
    visible = F, width = 300, height = 100
  )
  
  # create main group
  main_group <- ggroup(
    container = ui,  
    horizontal = F, 
    use.scrollwindow = T
  )
  
  layout <- glayout(
    homogeneous = FALSE, 
    container = main_group, 
    horizontal = FALSE
  )
  
  # -- création des groupes de l'interface
  # set up
  num <- 1
  title_counter <- 1
  ui_elements_list <- c()
  
  # ---- Arbres vivants ----
  living_tree_label <-  glabel(
    text = "Arbres vivants :",
    container = layout
  )
  font(living_tree_label) <- font3
  layout[num, 1] <- living_tree_label
  # update
  num <- num + title_counter
  
  # -- toutes tiges confondues ----
  group_name <- "Toutes tiges confondues"
  
  # create groups
  all_tree_groups <- create_group(
    layout, group_combination, group_name
  )
  all_tree_group <- all_tree_groups[[1]]
  all_tree_frame <- all_tree_groups[[2]]
  
  # add in window
  layout[num, 1] <- all_tree_group
  
  # save window elements in list
  # ----- create list
  all_tree_ui_elements <- list(
    all_tree_group,
    all_tree_frame
  )
  names(all_tree_ui_elements) <- c("group", "frame")
  # ----- add to main list
  ui_elements_list <- 
    c(ui_elements_list, list(all_tree_ui_elements))
  names(ui_elements_list)[num - title_counter] <- 
    "all_tree_ui_elements"
  
  # update num
  num = num + 1
  
  
  # -- toutes tiges de franc-pied condonfues ----
  group_name <- "Toutes tiges de franc-pied\nconfondues"
  
  # create groups
  all_free_tree_groups <- create_group(
    layout, group_combination, group_name
  )
  all_free_tree_group <- all_free_tree_groups[[1]]
  all_free_tree_frame <- all_free_tree_groups[[2]]
  
  # add in window
  layout[num, 1] <- all_free_tree_group
  
  # save window elements in list
  # ----- create list
  all_free_tree_ui_elements <- list(
    all_free_tree_group,
    all_free_tree_frame
  )
  names(all_free_tree_ui_elements) <- c("group", "frame")
  # ----- add to main list
  ui_elements_list <- 
    c(ui_elements_list, list(all_free_tree_ui_elements))
  names(ui_elements_list)[num - title_counter] <- 
    "all_free_tree_ui_elements"
  
  # update num
  num = num + 1
  
  
  # -- précomptables de franc-pied ----
  group_name <- "Pr\u00E9comptables de franc-pied"
  
  # create groups
  growing_stock_tree_groups <- create_group(
    layout, group_combination, group_name
  )
  growing_stock_tree_group <- growing_stock_tree_groups[[1]]
  growing_stock_tree_frame <- growing_stock_tree_groups[[2]]
  
  # add in window
  layout[num, 1] <- growing_stock_tree_group
  
  # save window elements in list
  # ----- create list
  growing_stock_tree_ui_elements <- list(
    growing_stock_tree_group,
    growing_stock_tree_frame
  )
  names(growing_stock_tree_ui_elements) <- c("group", "frame")
  # ----- add to main list
  ui_elements_list <- 
    c(ui_elements_list, list(growing_stock_tree_ui_elements))
  names(ui_elements_list)[num - title_counter] <- 
    "growing_stock_tree_ui_elements"
  
  # update num
  num = num + 1
  
  
  # -- perches de franc-pied ----
  group_name <- "Perches de franc-pied"
  
  # create groups
  pole_groups <- create_group(
    layout, group_combination, group_name
  )
  pole_group <- pole_groups[[1]]
  pole_frame <- pole_groups[[2]]
  
  # add in window
  layout[num, 1] <- pole_group
  
  # save window elements in list
  # ----- create list
  pole_ui_elements <- list(
    pole_group,
    pole_frame
  )
  names(pole_ui_elements) <- c("group", "frame")
  # ----- add to main list
  ui_elements_list <- 
    c(ui_elements_list, list(pole_ui_elements))
  names(ui_elements_list)[num - title_counter] <- 
    "pole_ui_elements"
  
  # update num
  num = num + 1
  
  
  # -- taillis
  group_name <- "Taillis"
  
  # create groups
  taillis_groups <- create_group(
    layout, group_combination, group_name
  )
  taillis_group <- taillis_groups[[1]]
  taillis_frame <- taillis_groups[[2]]
  
  # add in window
  layout[num, 1] <- taillis_group
  
  # save window elements in list
  # ----- create list
  taillis_ui_elements <- list(
    taillis_group,
    taillis_frame
  )
  names(taillis_ui_elements) <- c("group", "frame")
  # ----- add to main list
  ui_elements_list <- 
    c(ui_elements_list, list(taillis_ui_elements))
  names(ui_elements_list)[num - title_counter] <- 
    "taillis_ui_elements"
  
  # update num
  num = num + 1
  # ---- / \ ----
  
  
  
  # ---- Régénération ----
  group_name <- "R\u00E9g\u00E9n\u00E9ration"
  regeneration_label <- glabel(
    text = group_name,
    container = layout
  )
  font(regeneration_label) <- font3
  layout[num, 1] <- regeneration_label
  # update
  title_counter <- title_counter + 1
  num <- num + 1
  
  # create groups
  all_regeneration_groups <- create_group(
    layout, group_combination, group_name
  )
  all_regeneration_group <- all_regeneration_groups[[1]]
  all_regeneration_frame <- all_regeneration_groups[[2]]
  
  # add in window
  layout[num, 1] <- all_regeneration_group
  
  # save window elements in list
  # ----- create list
  all_regeneration_ui_elements <- list(
    all_regeneration_group,
    all_regeneration_frame
  )
  names(all_regeneration_ui_elements) <- c("group", "frame")
  # ----- add to main list
  ui_elements_list <- 
    c(ui_elements_list, list(all_regeneration_ui_elements))
  names(ui_elements_list)[num - title_counter] <- 
    "all_regeneration_ui_elements"
  
  # update num
  num = num + 1
  # ----- / \ -----
  
  
  
  # ---- Bois mort ----
  deadwood_label <-  glabel(
    text = "Bois mort :",
    container = layout
  )
  font(deadwood_label) <- font3
  layout[num, 1] <- deadwood_label
  # update
  title_counter <- title_counter + 1
  num <- num + 1
  
  # -- bois mort total ----
  group_name <- "Bois mort total"
  
  # create groups
  all_deadwood_groups <- create_group(
    layout, group_combination, group_name
  )
  all_deadwood_group <- all_deadwood_groups[[1]]
  all_deadwood_frame <- all_deadwood_groups[[2]]
  
  # add in window
  layout[num, 1] <- all_deadwood_group
  
  # save window elements in list
  # ----- create list
  all_deadwood_ui_elements <- list(
    all_deadwood_group,
    all_deadwood_frame
  )
  names(all_deadwood_ui_elements) <- c("group", "frame")
  # ----- add to main list
  ui_elements_list <- 
    c(ui_elements_list, list(all_deadwood_ui_elements))
  names(ui_elements_list)[num - title_counter] <- 
    "all_deadwood_ui_elements"
  
  # update num
  num = num + 1
  
  
  # -- bois mort au sol ----
  group_name <- "Bois mort au sol"
  
  # create groups
  fallen_deadwood_groups <- create_group(
    layout, group_combination, group_name
  )
  fallen_deadwood_group <- fallen_deadwood_groups[[1]]
  fallen_deadwood_frame <- fallen_deadwood_groups[[2]]
  
  # add in window
  layout[num, 1] <- fallen_deadwood_group
  
  # save window elements in list
  # ----- create list
  fallen_deadwood_ui_elements <- list(
    fallen_deadwood_group,
    fallen_deadwood_frame
  )
  names(fallen_deadwood_ui_elements) <- c("group", "frame")
  # ----- add to main list
  ui_elements_list <- 
    c(ui_elements_list, list(fallen_deadwood_ui_elements))
  names(ui_elements_list)[num - title_counter] <- 
    "fallen_deadwood_ui_elements"
  
  # update num
  num = num + 1
  
  
  # -- bois mort sur pied ----
  group_name <- "Bois mort sur pied"
  
  # create groups
  standing_deadwood_groups <- create_group(
    layout, group_combination, group_name
  )
  standing_deadwood_group <- standing_deadwood_groups[[1]]
  standing_deadwood_frame <- standing_deadwood_groups[[2]]
  
  # add in window
  layout[num, 1] <- standing_deadwood_group
  
  # save window elements in list
  # ----- create list
  standing_deadwood_ui_elements <- list(
    standing_deadwood_group,
    standing_deadwood_frame
  )
  names(standing_deadwood_ui_elements) <- c("group", "frame")
  # ----- add to main list
  ui_elements_list <- 
    c(ui_elements_list, list(standing_deadwood_ui_elements))
  names(ui_elements_list)[num - title_counter] <- 
    "standing_deadwood_ui_elements"
  
  # update num
  num = num + 1
  # ----- / \ -----
  
  # -- set window visible
  visible(ui) <- TRUE
  
  # -- retour de la fonction create_choosing_group_ui
  # return(dispositif_group) # debug
  return(list(
    ui = ui,
    ui_elements_list = ui_elements_list
  ))
}

#' Widget 'Exécuter' de l'étape d'agrégation des résultats par placettes.
#' @description Cette fonction permet de choisir les caractéristiques (Essence, 
#' Catégories de diamètre, ...) par lesquelles les résultats d'analyse par arbres
#' doivent être agrégés. Ce choix est à réaliser par le biais d'une autre fenêtre
#' d'interface que génère la fonction.
#' 
#' @param repPSDRF = répertoire de travail
#'
#' @author Demets Valentin
#'
#' @importFrom gWidgets2 gcheckbox
#' @importFrom gWidgets2 delete
#' @importFrom gWidgets2 gframe
#' 
#' @export

# --------------- # INTERFACE AGREGATION PAR PLACETTES # --------------- #
build_ui_aggregation_by_plot <- function(repPSDRF) {
  # -- set up
  # table de correspondance (widget / pop / attributs)
  load(file.path(
    repPSDRF, 
    "tables/attributes_combination_by_pop.Rdata"
  ))
  # shape group_combination
  group_combination <- 
    attributes_combination_by_pop %>% 
    rename(
      variable = pop,
      value = label
    ) %>% 
    select(variable, call, data, value, attribute)
  ui_title <- "Choix des agr\u00E9gations par placettes :"
  
  # -- chargement des données
  load("tables/psdrfDonneesBrutes.Rdata")
  load("tables/psdrfCodes.Rdata")
  
  # -- list des tables pour le choix du dispositif/pour le calcul du dernier cycle/ à filtrer
  df_list <- load("tables/psdrfTablesBrutes.Rdata") # repPSDRF sous-entendu
  tables <- df_list # TODO : unifier tables et df_list
  
  # -- choix du dispositif
  check_all_msg <- "Editer les r\u00E9sultats pour tous les dispositifs"
  disp_list <- choose_disp(df_list, Dispositifs, check_all_msg) # TODO : laisser le choix du dispositif ?(même si déjà fait au job4)
  last_cycle <- get_last_cycle(df_list, disp_list)
  
  # -- filtre de la table "Placettes"
  filter_by_disp(tables, disp_list, last_cycle)
  
  # -- fenêtre de choix de caractéristiques
  get_choosing_caract_ui <- create_choosing_caract_ui(
    group_combination, ui_title
  )
  ui <- get_choosing_caract_ui[[1]]
  ui_elements_list <- get_choosing_caract_ui[[2]]
  
  ##### ok button #####
  gbutton(
    text = "Ok", container = ui$children[[1]], 
    handler = function(h, ...) {
      # -- set up
      combination_table <- data.frame()
      
      # -- loop to get choices made in ui
      for (i in 1:length(ui_elements_list)) {
        # print(i) # debug
        # élément
        ui_element <- ui_elements_list[i]
        
        # group choisi ?
        choose_group <- 
          svalue(ui_element[[1]]$group$children[[1]])
        if (choose_group) {
          # get group name
          call_name <- names(ui_element)
          call_name <- str_remove(call_name, "_ui_elements")
          
          # get chosen values
          group_values <- 
            if (call_name != "dispositif") {
              svalue(ui_element[[1]]$frame$children[[1]])
            } else {
              disp_num
            }
          
          # extract group_combination
          tmp <- 
            group_combination %>% 
            filter(call == call_name)
          if (length(group_values) == 0) {
            tmp <- 
              tmp %>% 
              mutate(
                value = NA,
                attribute = NA
              ) %>% 
              distinct()
          } else {
            tmp <- tmp %>% filter(value %in% group_values)
          }
          
          # stack chosen group combination
          combination_table <- 
            combination_table %>% rbind(tmp)
        }
      } # end of loop 1:length(a)
      
      # security
      if (dim(combination_table)[1] == 0) {
        warning(
          "Aucune caractéristique s\u00E9lectionn\u00E9" 
        )
      }
      
      # superassignement
      # results_by_plot_to_get <<- 
      #   combination_table %>% 
      #   select(data, attribute) %>%
      #   mutate(var = as.numeric(factor(attribute))) %>% 
      #   spread(var, attribute)
      
      
      # -- get all combination in results_by_plot_to_get
      results_by_plot_to_get <- data.frame()
      for (pop in unique(combination_table$data)) {
        # pop <- unique(combination_table$data)[1] # debug
        s <- with(combination_table, attribute[data == pop])
        z <- y <- x <- w <- v <- u <- t <- s
      s <- c(NA, s[s %in% c("Essence", "EssReg", "EssRegPar")])
      t <- c(NA, t[t %in% c("Cat","Classe")])
      u <- c(NA, u[u %in% "CodeEcolo"])
      v <- c(NA, v[v %in% "CodeSanit"])
      w <- c(NA, w[w %in% "Coupe"])
      x <- c(NA, x[x %in% "StadeD"])
      y <- c(NA, y[y %in% "StadeE"])
      z <- c(NA, z[z %in% "Type"])
      
      tmp <- expand.grid(
        s, t, u, v, w, x, y, z,
        KEEP.OUT.ATTRS = FALSE,
        stringsAsFactors = F
      ) %>% 
        mutate(data = pop) %>% 
        select(last_col(), everything())
      results_by_plot_to_get <- 
        results_by_plot_to_get %>% 
        rbind(tmp)
      }
      
      # hide window
      visible(ui) <- FALSE
      
      # -- call agregArbres ----
      psdrf_AgregArbres(
        repPSDRF, results_by_plot_to_get,
        repPSDRF, disp_list, last_cycle
      )
    }
  )
}


#' Widget 'Exécuter' de l'étape d'agrégation des résultats par ensembles.
#' @description Cette fonction permet de choisir les ensembles (Groupe, Strate, ...)
#' par lesquelles les résultats d'analyse par placettes doivent être agrégés. Ce choix
#' est à réaliser par le biais d'une autre fenêtre d'interface que génère la fonction.
#' 
#' @param repPSDRF = répertoire de travail
#'
#' @author Demets Valentin
#'
#' @importFrom gWidgets2 gcheckbox
#' @importFrom gWidgets2 delete
#' @importFrom gWidgets2 gframe
#' 
#' @export

# --------------- # INTERFACE AGREGATION PAR ENSEMBLES # --------------- #
build_ui_aggregation_by_group <- function(repPSDRF) {
  # -- chargement des données
  load("tables/psdrfDonneesBrutes.Rdata")
  load("tables/psdrfCodes.Rdata")
  
  # -- list des tables pour le choix du dispositif/pour le calcul du dernier cycle/ à filtrer
  df_list <- load("tables/psdrfTablesBrutes.Rdata") # repPSDRF sous-entendu
  # # loading data # TODO : revoir gestion de dips_num et combination table
  # df_listload(file.path(
  #   repPSDRF, 
  #   "tables/psdrfDonneesBrutes.Rdata"
  # ))
  
  # -- choix du dispositif
  check_all_msg <- "Editer les r\u00E9sultats pour tous les dispositifs"
  disp_list <- choose_disp(df_list, Dispositifs, check_all_msg) # TODO : laisser le choix du dispositif ?(même si déjà fait au job4)
  last_cycle <- get_last_cycle(df_list, disp_list)
  
  # -- filtre de la table "Placettes"
  tables <- "Placettes"
  filter_by_disp(tables, disp_list, last_cycle)
  
  # parameters
  group_combination <- 
    Placettes %>% 
    # filter(NumDisp == disp_num) %>% 
    select(
      NumDisp, Strate, Habitat, Station, Typologie, # NumDisp, 
      Groupe, Groupe1, Groupe2, Gestion
    ) %>% 
    rename("Dispositif" = "NumDisp") %>%
    gather(variable, value) %>% 
    filter(!is.na(value)) %>% 
    mutate(
      variable = factor(
        variable, 
        levels = c(
          "Dispositif", "Strate", "Habitat", "Station", #"Dispositif", 
          "Typologie", "Groupe", "Groupe1", "Groupe2", 
          "Gestion"
        )
      ),
      call = tolower(variable)
    ) %>% 
    arrange(variable, call, value) %>% 
    distinct()
  # -- define group_list # TODO : redondant : à rendre unique
  group_list <- unique(group_combination$variable)
  
  # -- fenêtre de choix de caractéristiques
  get_choosing_group_combination_ui <- 
    create_choosing_group_combination_ui(group_combination)
  ui <- 
    get_choosing_group_combination_ui[[1]]
  ui_layout <- 
    get_choosing_group_combination_ui[[2]]
  
  ##### ok button #####
  gbutton(
    text = "Ok", container = ui$children[[1]], 
    handler = function(h, ...) {
      
      # initialisation
      combination_table <- 
        data.frame(
          id = as.character(group_list),
          stringsAsFactors = F
        )
      
      # -- get ui choices from layout object
      layout_rows_to_check <- c(2, 5, 7, 9)
      for (i in layout_rows_to_check) {
        print(i) # debug
        
        # set up
        col_name <- paste0("V", i)
        quoted_col_name <- quo(!!parse_expr(col_name))
        
        # get ui choices
        vars <- 
          if (i == 2) {
            c("Dispositif", svalue(ui_layout[i, 1]))
          } else {
            svalue(ui_layout[i, 1])
          }
        tmp <- 
          data.frame(
            var = unique(vars),
            stringsAsFactors = F
          ) %>% 
          distinct() %>% # suppress Disp if duplicate
          mutate(id = var)
        
        if (dim(tmp)[1] >= 2) {
          # stack choices
          combination_table <- 
            combination_table %>% 
            left_join(tmp, by = "id") %>% 
            rename(!!quoted_col_name := var)
        }
      }
      
      # no choice => results by stands
      if (dim(combination_table)[2] == 1) {
        tmp <- 
          data.frame(
            V2 = "Dispositif",
            stringsAsFactors = F
          ) %>% 
          mutate(id = V2)
        
        combination_table <- 
          combination_table %>% 
          left_join(tmp, by = "id")
      }
        
      # superassignement
      results_by_group_to_get <<- 
        combination_table %>% 
        gather(row, variable, -id) %>% 
        mutate(
          id = ifelse(
            id == "Dispositif", "Disp", id
          ),
          variable = ifelse(
            variable == "Dispositif", "Disp", variable
          ),
          variable = factor(variable, levels = unique(id))
        ) %>% 
        select(-id) %>%
        filter(!is.na(variable)) %>% 
        mutate(value = variable) %>% 
        spread(variable, value) %>% 
        select(-row)
      
      # hide window
      visible(ui) <- FALSE
      
      # -- call AgregPlacettes ----
      psdrf_AgregPlacettes(
        repPSDRF, results_by_group_to_get,
        repPSDRF, disp_list, last_cycle
      )
    })
}


#' Interface de traitement des données
#' @description Cette fonction définit l'organisation et permet l'affichage de 
#' l'interface de traitement des données
#'
#' @author Demets Valentin
#'
#' @importFrom gWidgets2 gnotebook
#' @importFrom gWidgets2 addSpring
#' 
#' @export

##### Interface traitement des données #####
Interface_Traitement <- function() {
  ###### Cadre général #####
  wPSDRF <- gwindow(
    "Traitement de donn\u00E9es PSDRF", 
    visible = F, 
    width = 500, height = 500
  )
  nb <- gnotebook(container = wPSDRF)
  ###### 1/ Onglet traitement des données #####
  simple_analysis_tab <- ggroup(
    container = nb, 
    horizontal = F, 
    label = "Traitement des donn\u00E9es d'inventaire (livret PSDRF)"
  )
  # choix du répertoire de travail
  wd_sa <- set_wd_widget(simple_analysis_tab)
  gseparator(
    horizontal = T, 
    container = simple_analysis_tab
  )
  
  ##### 1.1/ 1er sous-cadre (haut) #####
  import_and_check_group_sa <- ggroup(
    container = simple_analysis_tab, 
    horizontal = T
  )
  gseparator(
    horizontal = T, 
    container = simple_analysis_tab
  )
  
  # -- bloc Import
  # choix de l'emplacement de gfListes + du répertoire contenant les classeurs d'inventaire
  import_group_sa <- ggroup(
    container = import_and_check_group_sa, 
    horizontal = F
  )
  import_data_widget(import_group_sa, wd_sa)
  
  gseparator(
    horizontal = F,
    container = import_and_check_group_sa
  )
  
  # -- bloc Verif
  check_group_sa <- ggroup(
    container = import_and_check_group_sa, 
    horizontal = F
  )
  check_data_widget(check_group_sa, wd_sa)
  
  ##### 1.2/ 2eme sous-cadre (bas) #####
  # -- bloc Sorties
  # output_group_sa <- ggroup(container = simple_analysis_tab, horizontal = F)
  output_widget(simple_analysis_tab, wd_sa, tab = 1)
  gseparator(horizontal = T, container = simple_analysis_tab)
  
  # -- bloc Remesures
  remeasure_tools_widget(simple_analysis_tab, wd_sa)
  
  
  ###### 2/ Onglet traitement des données #####
  cross_analysis_tab <- ggroup(
    container = nb,
    horizontal = F,
    label = "Traitement des donn\u00E9es d'inventaire (analyses transversales)"
  )
  # choix du répertoire de travail
  wd_ca <- set_wd_widget(cross_analysis_tab)
  gseparator(
    horizontal = T, 
    container = cross_analysis_tab
  )
  
  ##### 2.1/ 1er sous-cadre (haut) #####
  import_and_check_group_ca <- ggroup(
    container = cross_analysis_tab,
    horizontal = T
  )
  gseparator(
    horizontal = T,
    container = cross_analysis_tab
  )
  
  # -- bloc Import
  # choix de l'emplacement de gfListes + du répertoire contenant les classeurs d'inventaire
  import_group_ca <- ggroup(
    container = import_and_check_group_ca,
    horizontal = F
  )
  import_data_widget(import_group_ca, wd_ca)
  
  gseparator(
    horizontal = F,
    container = import_and_check_group_ca
  )
  
  # -- bloc Verif
  verif_group_ca <- ggroup(
    container = import_and_check_group_ca, 
    horizontal = F
  )
  verif_ca <- check_data_widget(verif_group_ca, wd_ca)
  
  ##### 2.2/ 2eme sous-cadre (bas) #####
  process_and_output_group_ca <- ggroup(
    container = cross_analysis_tab,
    horizontal = T
  )
  # -- bloc Traitement
  process_group_ca <- ggroup(
    container = process_and_output_group_ca,
    horizontal = F
  )
  process_data_widget(process_group_ca, wd_ca)
  gseparator(
    horizontal = F, 
    container = process_and_output_group_ca
  )
  
  # -- bloc Sorties
  output_group_ca <- ggroup(
    container = process_and_output_group_ca,
    horizontal = F
  )
  output_widget(output_group_ca, wd_ca, tab = 2) # TODO : intérêt de créer des objets pour les widgets ?
  gseparator(horizontal = T, container = output_group_ca)
  
  # -- bloc Remesures
  remeasure_tools_widget(output_group_ca, wd_ca)
  
  # -- default value
  svalue(nb) <- 1
  visible(wPSDRF) <- TRUE
}

