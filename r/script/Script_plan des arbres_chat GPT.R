library(readxl)
library(dplyr)
library(ggplot2)

# =========================
# 1. Charger les données
# =========================
df <- read_excel("test chat GPT.xlsx")

# Vérification minimale des colonnes attendues
cols_attendues <- c("NumPlac", "Essence", "Azimut", "Dist", "Diam1")
cols_manquantes <- setdiff(cols_attendues, names(df))

if (length(cols_manquantes) > 0) {
  stop(
    paste(
      "Colonnes manquantes dans le fichier :",
      paste(cols_manquantes, collapse = ", ")
    )
  )
}

# Si la colonne numéro d'arbre n'existe pas, on en crée une
if (!"NumArbre" %in% names(df)) {
  df <- df %>%
    group_by(NumPlac) %>%
    mutate(NumArbre = row_number()) %>%
    ungroup()
}

# Nettoyage
df <- df %>%
  filter(
    !is.na(NumPlac),
    !is.na(Essence),
    !is.na(Azimut),
    !is.na(Dist),
    !is.na(Diam1)
  )

# =========================
# 2. Conversion Azimut/Distance -> x/y
# =========================
# Convention forestière :
# 0   = Nord
# 100 = Est
# 200 = Sud
# 300 = Ouest
# sens horaire

df <- df %>%
  mutate(
    angle_rad = Azimut * 2 * pi / 400,
    x = Dist * sin(angle_rad),
    y = Dist * cos(angle_rad)
  )

# =========================
# 3. Paramètres graphiques
# =========================

# Rayon max commun à toutes les placettes
rmax <- ceiling(max(df$Dist, na.rm = TRUE))

# Taille modérée des cercles selon Diam1
range_diam <- range(df$Diam1, na.rm = TRUE)

if (diff(range_diam) == 0) {
  df <- df %>% mutate(taille_point = 5)
} else {
  df <- df %>%
    mutate(
      taille_point = 2 + 6 * (Diam1 - range_diam[1]) / diff(range_diam)
    )
}

# =========================
# 4. Préparer les labels des 5 plus gros arbres
# =========================
df_labels <- df %>%
  filter(Diam1 > 20) %>%
  mutate(
    label = paste0(round(Diam1, 1), " cm")
  )

# =========================
# 5. Données pour les cercles concentriques
# =========================
angles_cercle <- seq(0, 2 * pi, length.out = 500)

rayons <- pretty(c(0, rmax), n = 5)
rayons <- rayons[rayons > 0]

cercles_df <- do.call(
  rbind,
  lapply(rayons, function(r) {
    data.frame(
      rayon = r,
      x = r * cos(angles_cercle),
      y = r * sin(angles_cercle)
    )
  })
)

# =========================
# 6. Fonction de tracé
# =========================
plot_placette <- function(data_placette, data_labels, num_plac, rmax_global, cercles_df) {
  
  ggplot() +
    # Cercles concentriques
    geom_path(
      data = cercles_df,
      aes(x = x, y = y, group = rayon),
      colour = "grey75",
      linewidth = 0.3
    ) +
    
    # Axes cardinaux
    geom_segment(aes(x = -rmax_global, y = 0, xend = rmax_global, yend = 0),
                 colour = "grey70", linewidth = 0.3) +
    geom_segment(aes(x = 0, y = -rmax_global, xend = 0, yend = rmax_global),
                 colour = "grey70", linewidth = 0.3) +
    
    # Arbres
    geom_point(
      data = data_placette,
      aes(x = x, y = y, size = taille_point, fill = Essence),
      shape = 21,
      colour = "black",
      alpha = 0.75,
      stroke = 0.3
    ) +
    
    # Labels des 5 plus gros arbres
    geom_text(
      data = data_labels,
      aes(x = x, y = y, label = label),
      size = 3,
      fontface = "bold",
      vjust = -0.8,
      lineheight = 0.9
    ) +
    
    # Centre de placette
    geom_point(aes(x = 0, y = 0), shape = 4, size = 3, stroke = 0.8) +
    
    # Repères cardinaux
    annotate("text", x = 0, y = rmax_global + 0.7, label = "N", fontface = "bold", size = 5) +
    annotate("text", x = rmax_global + 0.7, y = 0, label = "E", fontface = "bold", size = 5) +
    annotate("text", x = 0, y = -(rmax_global + 0.7), label = "S", fontface = "bold", size = 5) +
    annotate("text", x = -(rmax_global + 0.7), y = 0, label = "O", fontface = "bold", size = 5) +
    
    coord_equal(
      xlim = c(-(rmax_global + 1.5), rmax_global + 1.5),
      ylim = c(-(rmax_global + 1.5), rmax_global + 1.5),
      expand = FALSE
    ) +
    scale_size_identity() +
    labs(
      title = paste("Placette", num_plac),
      x = NULL,
      y = NULL,
      fill = "Essence"
    ) +
    theme_minimal(base_size = 12) +
    theme(
      panel.grid = element_blank(),
      axis.text = element_blank(),
      axis.ticks = element_blank(),
      legend.position = "right",
      plot.title = element_text(hjust = 0.5, face = "bold")
    )
}

# =========================
# 7. Export PDF multipage
# =========================
pdf("radars_placettes_R.pdf", width = 8, height = 8)

for (plac in sort(unique(df$NumPlac))) {
  data_plac <- df %>% filter(NumPlac == plac)
  data_lab  <- df_labels %>% filter(NumPlac == plac)
  
  p <- plot_placette(data_plac, data_lab, plac, rmax, cercles_df)
  print(p)
}

dev.off()

cat("PDF généré : radars_placettes_R.pdf\n")