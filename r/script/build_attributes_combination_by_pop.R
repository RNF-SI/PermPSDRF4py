TabDataPlac <- data.frame(
  Nom1 = c(
    "Toutes tiges confondues", 
    "Toutes tiges de franc-pied\nconfondues", 
    "Pr\u00E9comptables de franc-pied", 
    "Perches de franc-pied", 
    "Taillis", 
    "Occurences des\nmicro-habitats", 
    "R\u00E9g\u00E9n\u00E9ration", 
    "Bois mort total", 
    "Bois mort au sol", 
    "Bois mort sur pied"
  ), 
  Num1 = 1:10, 
  Caract = c(
    rep("CaractTiges", 6), "CaractRege", 
    rep("CaractBMS", 2), "CaractBMP"
  ), 
  Nom2 = c(
    "Tot", "Fpied", "Den", "Per", "Taillis", "Codes", 
    "Rege", "BM", "BMS", "BMP"), 
  Donnees = c(
    rep("Dendro", 4), "Taillis", "Codes", 
    "Rege", "BM", "BMS", "BMP"
  ), 
  stringsAsFactors = F
)
CaractTiges <- data.frame(
  Nom1 = c(
    "Essence", "Regroupements d'essences", 
    "Regroupements d'essences particuli\u00E8res", 
    "Cat\u00E9gories de bois", "Classes de diam\u00E8tre", 
    "Notations \u00E9cologiques", "Code sanitaire", 
    "Pr\u00E9l\u00E8vements/passage \u00E0 la futaie"
  ), 
  Nom2 = c(
    "Essence", "EssReg", "EssRegPar", 
    "Cat", "Classe", 
    "CodeEcolo", "CodeSanit", "Coupe"
  ), 
  stringsAsFactors = F
)
CaractRege <- data.frame(
  Nom1 = c(
    "Essence", "Regroupements d'essences", 
    "Regroupements d'essences particuli\u00E8res"
  ), 
  Nom2 = c(
    "Essence", "EssReg", "EssRegPar"
  ), 
  stringsAsFactors = F
)
CaractBM <- data.frame(
  Nom1 = c(
    "Essence", "Regroupements d'essences", "Regroupements d'essences particuli\u00E8res", 
    "Cat\u00E9gories de bois", "Classes de diam\u00E8tre", 
    "Stade de d\u00E9composition du bois mort", 
    "Stade \u00E9corce du bois mort"
  ), 
  Nom2 = c(
    "Essence", "EssReg", "EssRegPar", 
    "Cat", "Classe", "StadeD", "StadeE"
  ), 
  stringsAsFactors = F
)
CaractBMS <- data.frame(
  Nom1 = c(
    "Essence", "Regroupements d'essences", 
    "Regroupements d'essences particuli\u00E8res", 
    "Cat\u00E9gories de bois", "Classes de diam\u00E8tre", 
    "Stade de d\u00E9composition du bois mort", 
    "Stade \u00E9corce du bois mort", 
    "El\u00E9ments apparus/disparus"
  ), 
  Nom2 = c(
    "Essence", "EssReg", "EssRegPar", 
    "Cat", "Classe", "StadeD", "StadeE", "Coupe"
  ), 
  stringsAsFactors = F
)
CaractBMP <- data.frame(
  Nom1 = c(
    "Essence", "Regroupements d'essences", 
    "Regroupements d'essences particuli\u00E8res", 
    "Cat\u00E9gories de bois", "Classes de diam\u00E8tre", 
    "Stade de d\u00E9composition du bois mort", 
    "Stade \u00E9corce du bois mort", 
    "Type de bois mort sur pied", 
    "El\u00E9ments apparus/disparus"
  ), 
  Nom2 = c(
    "Essence", "EssReg", "EssRegPar", 
    "Cat", "Classe", "StadeD", "StadeE", "Type", "Coupe"
  ), 
  stringsAsFactors = F
)

# combination_table <- 
#   CaractTiges %>% 
#   rbind(CaractRege) %>% 
#   rbind(CaractBM) %>% 
#   rbind(CaractBMS) %>% 
#   rbind(CaractBMP) 

combination_table <- data.frame()
for (i in 1:dim(TabDataPlac)[1]) {
  pop <- TabDataPlac$Nom1[i]
  data <- TabDataPlac$Nom2[i]
  
  tmp <- 
    get(TabDataPlac$Caract[i]) %>% 
    mutate(
      pop = pop,
      data = data
    )
  combination_table <- combination_table %>% rbind(tmp)
}

df <- data.frame(
  pop = c(
    "Toutes tiges confondues", "Toutes tiges de franc-pied\nconfondues", 
    "Précomptables de franc-pied", "Perches de franc-pied", "Taillis", 
    "Occurences des\nmicro-habitats", "Régénération", "Bois mort total", 
    "Bois mort au sol", "Bois mort sur pied"
  ),
  call = c(
    "all_tree", "all_free_tree", "growing_stock_tree", "pole", "taillis", NA, "
    all_regeneration", "all_deadwood", "fallen_deadwood", "standing_deadwood"
  ),
  stringsAsFactors = FALSE
)
  
attributes_combination_by_pop <- 
  combination_table %>% 
  left_join(df, by = "pop") %>% 
  rename(label = Nom1, attribute = Nom2) %>% 
  select(pop, call, data, label, attribute)
save(attributes_combination_by_pop, file = "tables/attributes_combination_by_pop.Rdata")

load("tables/attributes_combination_by_pop.Rdata")
