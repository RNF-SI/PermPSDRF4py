create_choosing_group_combination_ui <- function(
  group_combination = NULL
  ) {
  # -- define group_list
  group_list <- unique(as.character(group_combination$variable))
  
  # -- initialisation
  # UI fonts
  font1 <- c("bold", "chocolate4")
  names(font1) <- c("weight", "color")
  
  font2 <- c("normal", "violetred4")
  names(font2) <- c("weight", "color")
  
  # -- création des cadres principaux de l'interface
  # fenêtre principale
  main_title <- "Choix des agr\u00E9gations par ensembles :"
  ui <- gwindow(main_title, visible = FALSE, width = 900, height = 50)
  
  # fenêtre pour le bois vivant
  main_group <- ggroup(container = ui, horizontal = F, use.scrollwindow = T)
  layout <- glayout(container = main_group, horizontal = F, use.scrollwindow = T)
  
  # -- création des groupes de l'interface
  # ---- ensembles à considérer individuellement ----
  separate_aggreg_label <- "Ensembles \u00E0 consid\u00E9rer individuellement (Dispositif consid\u00E9r\u00E9 par d\u00E9faut) :"
  separate_aggreg_checkgroup <- create_checkboxgroup(
    group_list[-which(group_list == "Dispositif")], 
    group_list[-which(group_list == "Dispositif")], 
    layout, horizontal_display = TRUE
  )
  
  # ---- croisements d'ensembles ----
  mixed_aggreg_label <- "Croisements entre les ensembles"
  
  # premier croisement
  first_mixed_aggreg_title <- "Premier croisement possible"
  first_mixed_aggreg_checkgroup <- create_checkboxgroup(
    group_list, group_list, layout, horizontal_display = TRUE
  )
  
  # deuxième croisement
  second_mixed_aggreg_title <- "Deuxième croisement possible"
  second_mixed_aggreg_checkgroup <- create_checkboxgroup(
    group_list, group_list, layout, horizontal_display = TRUE
  )
  
  # troisième croisement
  third_mixed_aggreg_title <- "Troisième croisement possible"
  third_mixed_aggreg_checkgroup <- create_checkboxgroup(
    group_list, group_list, layout, horizontal_display = TRUE
  )
  # ----- / \ -----
  
  # -- remplissage du layout
  layout[1, 1] <- separate_aggreg_label
  layout[2, 1] <- separate_aggreg_checkgroup
  
  layout[3, 1] <- mixed_aggreg_label
  layout[4, 1] <- first_mixed_aggreg_title
  layout[5, 1] <- first_mixed_aggreg_checkgroup
  layout[6, 1] <- second_mixed_aggreg_title
  layout[7, 1] <- second_mixed_aggreg_checkgroup
  layout[8, 1] <- third_mixed_aggreg_title
  layout[9, 1] <- third_mixed_aggreg_checkgroup
 
  # -- application des styles
  labels_layout_num <- c(1, 3)
  for (l in labels_layout_num) {
    font(layout[l, 1]) <- font1
  }
  
  titles_layout_num <- c(4, 6, 8)
  for (l in titles_layout_num) {
    font(layout[l, 1]) <- font2
  }
  
  # -- set window visible
  visible(ui) <- TRUE
  
  # -- retour de la fonction get_choosing_group_combination_ui
  return(list(ui = ui, layout = layout))
}
