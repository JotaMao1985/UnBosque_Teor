suppressMessages({library(survey); library(sampling); library(TeachingSampling); library(jsonlite)})
Sys.setlocale("LC_CTYPE", "en_US.UTF-8")
# survey.lonely.psu = "adjust" dice que hacer con un estrato de una sola
# unidad, donde s_h^2 no existe (modulo 5): en vez de abortar, survey centra
# ese estrato en la media general. En este capitulo NO se activa nunca -el
# estrato mas pequeno de agstrat tiene 21 condados-, y se fija aqui para que
# la cadena no dependa de la opcion global de quien la ejecute.
options(warn = 1, survey.lonely.psu = "adjust")

cat("\n###BLOQUE-R1###\n")
library(survey)   # svydesign, svymean, svytotal, svyratio y postStratify
# agpop y agstrat: la poblacion del curso y la muestra ESTRATIFICADA oficial
# de Lohr. agstrat no es agsrs: se sorteo por separado dentro de cada region.
agpop   <- read.csv("CSV data sets for SDA 3e/agpop.csv")
agstrat <- read.csv("CSV data sets for SDA 3e/agstrat.csv")
N <- nrow(agpop)

# La region parte los 3078 condados en 4 estratos. Las medias poblacionales
# estan lejisimas unas de otras: un condado del Oeste tiene en promedio
# OCHO veces mas superficie agricola que uno del Nordeste. Esa heterogeneidad ENTRE regiones es
# la que el estratificado va a convertir en precision.
data.frame(
  Nh    = tapply(agpop$acres92, agpop$region, length),
  media = round(tapply(agpop$acres92, agpop$region, mean), 0),
  sd    = round(tapply(agpop$acres92, agpop$region, sd), 0)
)
#>      Nh  media     sd
#> NC 1054 325951 271303
#> NE  220  90619  79365
#> S  1382 199140 243956
#> W   422 723344 835639

cat("\n###BLOQUE-R2###\n")
# El diseno se define POR ESTRATO: dentro de la region h se hace un MAS de
# n_h condados entre los N_h que hay. La probabilidad de inclusion de un
# condado depende solo de su estrato:
#   pi_k = n_h / N_h    y el peso de diseno es  w_k = 1/pi_k = N_h/n_h.
Nh <- table(agpop$region)
nh <- table(agstrat$region)
data.frame(region = names(Nh), Nh = as.numeric(Nh), nh = as.numeric(nh),
           pi = round(as.numeric(nh) / as.numeric(Nh), 5),
           peso = round(as.numeric(Nh) / as.numeric(nh), 5))
#>   region   Nh  nh      pi     peso
#> 1     NC 1054 103 0.09772 10.23301
#> 2     NE  220  21 0.09545 10.47619
#> 3      S 1382 135 0.09768 10.23704
#> 4      W  422  41 0.09716 10.29268

# agstrat ya trae ese peso en la columna strwt, y los pesos reconstruyen
# el tamano de la poblacion: la muestra "representa" a N condados.
sum(agstrat$strwt)
#> [1] 3078

cat("\n###BLOQUE-R3###\n")
# El estimador estratificado ES el pi-estimador del capitulo 2 con
# pi_k = n_h/N_h: la media estimada es la suma ponderada de las medias por
# estrato, y la varianza se suma estrato a estrato, cada uno con su fpc.
Wh     <- as.numeric(Nh) / N
ybar_h <- tapply(agstrat$acres92, agstrat$region, mean)
s2_h   <- tapply(agstrat$acres92, agstrat$region, var)
fh     <- as.numeric(nh) / as.numeric(Nh)

ybar_str <- sum(Wh * ybar_h)
V_str    <- sum(Wh^2 * (1 - fh) * s2_h / as.numeric(nh))
round(c(media = ybar_str, ee = sqrt(V_str)), 4)
#>     media        ee
#> 295560.77  16379.87

# El total se estima con N veces la media (o sumando N_h * ybar_h).
round(c(total = N * ybar_str, ee_total = N * sqrt(V_str)), 0)
#>     total  ee_total
#> 909736035  50417248

cat("\n###BLOQUE-R4###\n")
# survey necesita tres piezas del diseno: estratos, pesos y fpc por estrato.
agstrat$Nh <- as.numeric(Nh[agstrat$region])
dis <- svydesign(id = ~1, strata = ~region, weights = ~strwt,
                 fpc = ~Nh, data = agstrat)
svymean(~acres92, dis)
#>           mean    SE
#> acres92 295561 16380
confint(svymean(~acres92, dis))
#>            2.5 %   97.5 %
#> acres92 263456.8 327664.7
svytotal(~acres92, dis)
#>             total       SE
#> acres92 909736036 50417248

cat("\n###BLOQUE-R5###\n")
# Una proporcion es la media de una variable 0/1, asi que el mismo estimador
# sirve sin cambiar nada: proporcion de condados con menos de 200 000 acres.
agstrat$menor200k <- as.numeric(agstrat$acres92 < 200000)
p_h  <- tapply(agstrat$menor200k, agstrat$region, mean)
v_h  <- tapply(agstrat$menor200k, agstrat$region, var)
p_str <- sum(Wh * p_h)
V_p   <- sum(Wh^2 * (1 - fh) * v_h / as.numeric(nh))
round(c(proporcion = p_str, ee = sqrt(V_p)), 5)
#> proporcion         ee
#>    0.51391    0.02479

# Y survey da lo mismo:
dis <- update(dis, menor200k = as.numeric(acres92 < 200000))
svymean(~menor200k, dis)
#>              mean     SE
#> menor200k 0.51391 0.0248

cat("\n###BLOQUE-R5B###\n")
# Por que la formula de la varianza lleva n_h - 1 y no n_h: porque var() de
# una variable 0/1 ES exactamente n_h/(n_h - 1) * p_h (1 - p_h).
round(rbind(var_R   = v_h,
            formula = as.numeric(nh) / (as.numeric(nh) - 1) * p_h * (1 - p_h)), 6)
#>              NC       NE        S        W
#> var_R   0.21245 0.047619 0.221338 0.212195
#> formula 0.21245 0.047619 0.221338 0.212195

# Escrita literal, la 3.8 da la misma cifra que el bloque anterior:
V_38 <- sum((1 - fh) * Wh^2 * p_h * (1 - p_h) / (as.numeric(nh) - 1))
round(c(ec_3.8 = sqrt(V_38), bloque_R5 = sqrt(V_p)), 8)
#>     ec_3.8  bloque_R5
#> 0.02479456 0.02479456

# El TOTAL de unidades con la caracteristica es sum(N_h p_h), y su error
# estandar es N veces el de la proporcion (Lohr: V(t) = N^2 V(p)).
round(c(condados = sum(as.numeric(Nh) * p_h), ee = N * sqrt(V_p)), 3)
#> condados       ee
#> 1581.830   76.318
svytotal(~menor200k, dis)
#>            total     SE
#> menor200k 1581.8 76.318

# Los grados de libertad de un estratificado son n - H, no n - 1: cada
# estrato gasta uno en su propia media.
c(degf = degf(dis), n_menos_H = nrow(agstrat) - length(Nh))
#>      degf n_menos_H
#>       296       296
# El intervalo con la normal (el convenio del material) y con la t:
round(rbind(normal = confint(svymean(~menor200k, dis))[1, ],
            t_296  = confint(svymean(~menor200k, dis), df = degf(dis))[1, ]), 5)
#>          2.5 %  97.5 %
#> normal 0.46532 0.56251
#> t_296  0.46512 0.56271

# Cuando SI importa la t: cuando quedan pocos gl, o sea muchos estratos
# chicos. El exceso es cuanto mas ancho sale el intervalo que con la normal.
gl  <- c(296, 100, 50, 20, 10)
cua <- rbind(t = qt(0.975, gl), exceso_pct = 100 * (qt(0.975, gl) / qnorm(0.975) - 1))
colnames(cua) <- paste0("gl=", gl)
round(cua, 3)
#>            gl=296 gl=100 gl=50 gl=20  gl=10
#> t           1.968  1.984 2.009 2.086  2.228
#> exceso_pct  0.411  1.225 2.479 6.429 13.683

cat("\n###BLOQUE-R6###\n")
# Como repartir n = 300 entre los estratos? Todo sale de la poblacion:
# los tamanos N_h y las desviaciones S_h.
Sh  <- tapply(agpop$acres92, agpop$region, sd)
S2h <- tapply(agpop$acres92, agpop$region, var)
S2U <- var(agpop$acres92)

V_asig <- function(nh_) sum(Wh^2 * (1 - nh_ / as.numeric(Nh)) * S2h / nh_)

n_prop   <- round(300 * as.numeric(Nh) / N)
n_igual  <- rep(75, 4)
n_neyman <- round(300 * as.numeric(Nh) * Sh / sum(as.numeric(Nh) * Sh))
rbind(proporcional = n_prop, igual = n_igual, Neyman = n_neyman)
#>               NC NE   S   W
#> proporcional 103 21 135  41
#> igual         75 75  75  75
#> Neyman        86  5 102 107

# La varianza de cada asignacion, con el MAS de referencia (deff = V/V_MAS):
V_mas <- (1 - 300 / N) * S2U / 300
tabla <- c(MAS = V_mas, proporcional = V_asig(n_prop),
           igual = V_asig(n_igual), Neyman = V_asig(n_neyman))
round(rbind(ee = sqrt(tabla), deff = tabla / V_mas), 4)
#>           MAS proporcional      igual    Neyman
#> ee   23293.77   21123.9376 20059.1292 17290.784
#> deff     1.00       0.8224     0.7416     0.551

cat("\n###BLOQUE-R6B###\n")
# La asignacion optima lo es PARA UNA VARIABLE. agpop trae otra que tambien
# interesaria a una encuesta agricola, farms92 (numero de granjas), y que
# apenas correlaciona 0,147 con acres92 (modulo 6). Mismo deff, dos varas:
S2h_f    <- tapply(agpop$farms92, agpop$region, var)
V_asig_f <- function(nh_) sum(Wh^2 * (1 - nh_ / as.numeric(Nh)) * S2h_f / nh_)
V_mas_f  <- (1 - 300 / N) * var(agpop$farms92) / 300
deff2    <- function(nh_) c(acres92 = V_asig(nh_) / V_mas,
                            farms92 = V_asig_f(nh_) / V_mas_f)
round(cbind(proporcional = deff2(n_prop), igual = deff2(n_igual),
            Neyman_acres = deff2(n_neyman)), 4)
#>         proporcional  igual Neyman_acres
#> acres92       0.8224 0.7416        0.551
#> farms92       0.9723 1.1540        1.119

# La salida: interpolar. n_h propto N_h S_h^alpha va de la proporcional
# (alpha = 0) a Neyman (alpha = 1) pasando por todo lo de en medio.
reparte <- function(w, n) {          # reparto ENTERO que suma n exactamente
  exacto <- n * w / sum(w)
  nh     <- floor(exacto)
  falta  <- n - sum(nh)
  if (falta > 0) {
    orden <- order(exacto - nh, decreasing = TRUE)[seq_len(falta)]
    nh[orden] <- nh[orden] + 1
  }
  nh
}
alfas <- c(0, 0.25, 0.5, 0.75, 1)
comp  <- sapply(alfas, function(al) deff2(reparte(Wh * Sh^al, 300)))
colnames(comp) <- paste0("alfa=", alfas)
round(comp, 4)
#>         alfa=0 alfa=0.25 alfa=0.5 alfa=0.75 alfa=1
#> acres92 0.8224    0.6919   0.6108    0.5667  0.551
#> farms92 0.9723    0.9237   0.9304    0.9802  1.119

# El otro compromiso que sugiere Lohr: un minimo por estrato y el resto
# proporcional. Con 20 de piso sobre los 300:
round(deff2(reparte(Wh, 300 - 4 * 20) + 20), 4)
#> acres92 farms92
#>  0.7500  0.9491

# Y la ganancia de Neyman sobre la proporcional, en cerrado (sin fpc):
#   V_prop - V_Ney = (1/n) sum_h W_h (S_h - Sbarra)^2,  Sbarra = sum_h W_h S_h
Sbarra <- sum(Wh * Sh)
c(directa = (sum(Wh * S2h) - Sbarra^2) / 300,
  cerrada = sum(Wh * (Sh - Sbarra)^2) / 300)
#>   directa   cerrada
#> 146643787 146643787

cat("\n###BLOQUE-R7###\n")
# Asignacion optima con costos desiguales: entrevistar en el Oeste cuesta mas
# (condados enormes y dispersos) y en el Nordeste menos. Con presupuesto C y
# costo c_h por entrevista, la asignacion optima es
#   n_h proporcional a N_h S_h / sqrt(c_h),  escalada hasta agotar C.
ch <- c(NC = 10, NE = 6, S = 8, W = 18)
C  <- 3000
crudo  <- as.numeric(Nh) * Sh / sqrt(ch)
nh_opt <- C / sum(ch * crudo) * crudo
round(rbind(nh_optimo = nh_opt, costo = ch * nh_opt), 1)
#>              NC   NE     S      W
#> nh_optimo  79.9  6.3 105.3   73.4
#> costo     798.6 37.8 842.2 1321.4

# Cuantas entrevistas compra el presupuesto y que varianza consigue:
round(c(n_total = sum(nh_opt), costo_total = sum(ch * nh_opt),
        ee = sqrt(V_asig(nh_opt))), 2)
#>     n_total costo_total          ee
#>      264.85     3000.00    18916.33

cat("\n###BLOQUE-R7B###\n")
# Hasta aqui n = 300 fue un DATO. De donde sale? Del margen de error que se
# quiera. El capitulo 2 ya lo resolvio para el MAS: un 10% de error relativo
# sobre acres92 pedia 595 condados. La cuenta estratificada es la misma, con
# S^2 cambiado por v, la "variabilidad media por unidad" (la cita el modulo):
#   v = sum_h W_h^2 S_h^2 / a_h,  con a_h = n_h/n la asignacion RELATIVA
#   n = z^2 v / (e^2 + z^2 sum_h W_h S_h^2 / N)
# Notese que v depende de COMO se reparte, no de cuanto: por eso se puede
# decidir la asignacion antes que el tamano.
z <- qnorm(0.975)
e <- 0.10 * mean(agpop$acres92)   # el mismo objetivo del cap. 2: 10% de la media

a_rel <- cbind(proporcional = Wh,
               igual        = rep(1 / 4, 4),
               Neyman       = Wh * Sh / sum(Wh * Sh),
               con_costos   = (Wh * Sh / sqrt(ch)) / sum(Wh * Sh / sqrt(ch)))
v      <- apply(a_rel, 2, function(ah) sum(Wh^2 * S2h / ah))
n_str  <- z^2 * v / (e^2 + z^2 * sum(Wh * S2h) / N)
n_mas  <- z^2 * S2U / (e^2 + z^2 * S2U / N)
# v/S^2 es el deff SIN fpc: lo que el reparto ahorra por unidad.
round(c(MAS = 1, v / S2U), 3)
#>          MAS proporcional        igual       Neyman   con_costos
#>        1.000        0.821        0.749        0.577        0.596
# Y los condados que hacen falta, redondeando hacia arriba como se hace:
ceiling(c(MAS = n_mas, n_str))
#>          MAS proporcional        igual       Neyman   con_costos
#>          595          506          462          356          368

# Con proporcional, v es exactamente el promedio de las varianzas DENTRO,
# y con Neyman es el cuadrado del promedio de las desviaciones:
c(prop_ok   = isTRUE(all.equal(unname(v["proporcional"]), sum(Wh * S2h))),
  neyman_ok = isTRUE(all.equal(unname(v["Neyman"]), sum(Wh * Sh)^2)))
#>   prop_ok neyman_ok
#>      TRUE      TRUE

# Una encuesta no mide una sola variable. El mismo 10% sobre farms92, con
# LA MISMA asignacion proporcional (que no depende de la variable), pide
# otro tamano; el que se usa es el MAYOR de los dos.
S2h_f <- tapply(agpop$farms92, agpop$region, var)
e_f   <- 0.10 * mean(agpop$farms92)
n_f   <- z^2 * sum(Wh^2 * S2h_f / Wh) / (e_f^2 + z^2 * sum(Wh * S2h_f) / N)
ceiling(c(acres92 = unname(n_str["proporcional"]), farms92 = n_f,
          manda = max(n_str["proporcional"], n_f)))
#> acres92 farms92   manda
#>     506     214     506

cat("\n###BLOQUE-R7C###\n")
# Estratos de CERTEZA: unidades tan grandes que dejarlas al azar es regalar
# varianza. Se censan (n_h = N_h), asi que su fpc vale 0 y NO aportan nada a
# la varianza; su peso es 1 y se representan a si mismas.
orden   <- order(agpop$acres92, decreasing = TRUE)
gigante <- seq_len(N) %in% orden[1:31]          # el 1% mas grande del marco
round(c(condados = sum(gigante),
        pct_marco = 100 * sum(gigante) / N,
        pct_acres = 100 * sum(agpop$acres92[gigante]) / sum(agpop$acres92),
        S_con = sd(agpop$acres92),
        S_sin = sd(agpop$acres92[!gigante])), 2)
#>  condados pct_marco pct_acres     S_con     S_sin
#>     31.00      1.01      9.66 424686.68 309673.43

# El tamano que hace falta para el mismo 10%, censando a los gigantes y
# repartiendo el resto proporcionalmente entre las cuatro regiones:
resto  <- !gigante
Nh_r   <- table(agpop$region[resto])
Wh_r   <- as.numeric(Nh_r) / N                   # pesan sobre el marco ENTERO
S2h_r  <- tapply(agpop$acres92[resto], agpop$region[resto], var)
a_r    <- as.numeric(Nh_r) / sum(Nh_r)
v_r    <- sum(Wh_r^2 * S2h_r / a_r)
n_resto <- z^2 * v_r / (e^2 + z^2 * sum(Wh_r * S2h_r) / N)
ceiling(c(censados = sum(gigante), resto = n_resto,
          total = sum(gigante) + n_resto,
          sin_certeza = unname(n_str["proporcional"])))
#>    censados       resto       total sin_certeza
#>          31         285         316         506

cat("\n###BLOQUE-R8###\n")
# Definir los estratos: la variable de estratificacion importa mas que el
# numero de estratos. Cuatro maneras de partir agpop en 4 grupos, mismas
# n = 300 proporcionales, y la varianza que consigue cada una:
corta4 <- function(x) {
  q <- unique(quantile(x, probs = seq(0, 1, 0.25), type = 1))
  cut(x, breaks = q, include.lowest = TRUE, labels = FALSE)
}
V_con <- function(f) {
  Nh_ <- tapply(agpop$acres92, f, length)
  S2_ <- tapply(agpop$acres92, f, var)
  nh_ <- 300 * Nh_ / N
  sum((Nh_ / N)^2 * (1 - nh_ / Nh_) * S2_ / nh_)
}
set.seed(2026)
azar <- sample(rep(1:4, length.out = N))
opciones <- c(
  region            = V_con(agpop$region),
  cuartiles_acres87 = V_con(corta4(agpop$acres87)),
  cuartiles_farms92 = V_con(corta4(agpop$farms92)),
  al_azar           = V_con(azar)
)
round(rbind(ee = sqrt(opciones), deff = opciones / V_mas), 4)
#>          region cuartiles_acres87 cuartiles_farms92    al_azar
#> ee   21109.0721        17111.7990        23144.7268 23304.8326
#> deff     0.8212            0.5396            0.9872     1.0009

# Por que acres87 gana y farms92 no: como numero, acres87 predice acres92
# casi a la perfeccion, y farms92 casi nada.
round(c(acres87 = cor(agpop$acres92, agpop$acres87),
        farms92 = cor(agpop$acres92, agpop$farms92)), 4)
#> acres87 farms92
#>  0.9951  0.1470

cat("\n###BLOQUE-R8B###\n")
# La tabla de arriba ordena las particiones para acres92. Pero los estratos
# se eligen una vez para TODA la encuesta, no para una variable. El mismo
# deff con las dos varas del modulo 4:
V_con2 <- function(f, y) {
  Nh_ <- tapply(y, f, length)
  S2_ <- tapply(y, f, var)
  nh_ <- 300 * Nh_ / N
  sum((Nh_ / N)^2 * (1 - nh_ / Nh_) * S2_ / nh_)
}
particiones <- list(region            = agpop$region,
                    cuartiles_acres87 = corta4(agpop$acres87),
                    cuartiles_farms92 = corta4(agpop$farms92),
                    al_azar           = azar)
round(sapply(particiones,
             function(f) c(acres92 = V_con2(f, agpop$acres92) / V_mas,
                           farms92 = V_con2(f, agpop$farms92) / V_mas_f)), 4)
#>         region cuartiles_acres87 cuartiles_farms92 al_azar
#> acres92 0.8212            0.5396            0.9872  1.0009
#> farms92 0.9713            0.7925            0.3240  0.9997

# En la practica se estratifica con lo que trae el marco del ano anterior,
# y el censo de 1987 predice bien las DOS variables de 1992:
round(c(acres = cor(agpop$acres92, agpop$acres87),
        farms = cor(agpop$farms92, agpop$farms87)), 4)
#>  acres  farms
#> 0.9951 0.9944

cat("\n###BLOQUE-R8C###\n")
# Estratos con dos objetivos a la vez: el diseno del conteo anual de personas
# sin hogar de Nueva York (lo cita el texto del modulo), con los datos de una
# ciudad ficticia que lo imita (pitcount.csv). Las areas se clasifican en de
# ALTA y BAJA densidad; se censan las de alta (fraccion 1) y se muestrea 1 de
# cada 16 de las de baja.
pit <- read.csv("CSV data sets for SDA 3e/pitcount.csv")
dis_pit <- svydesign(id = ~1, strata = ~strat, weights = ~areawt,
                     fpc = ~popsize, data = pit)
c(areas_del_marco = sum(tapply(pit$popsize, pit$strat, function(x) x[1])),
  areas_visitadas = nrow(pit))
#> areas_del_marco areas_visitadas
#>            1000             100
svytotal(~y, dis_pit)
#>   total     SE
#> y   496 70.793

# Lo que aporta cada mitad del diseno al conteo y a la incertidumbre:
svyby(~y, ~density, dis_pit, svytotal)
#>      density   y       se
#> High    High 224  0.00000
#> Low      Low 272 70.79296

cat("\n###BLOQUE-R9###\n")
# Por que gana estratificar? La descomposicion ANOVA de la poblacion:
# la variabilidad total se parte en ENTRE regiones y DENTRO de regiones.
# El estratificado elimina de la varianza el termino ENTRE: solo paga el DENTRO.
media_U <- mean(agpop$acres92)
SST <- sum((agpop$acres92 - media_U)^2)
SSB <- sum(as.numeric(Nh) * (tapply(agpop$acres92, agpop$region, mean) - media_U)^2)
SSW <- SST - SSB
round(c(R2_entre = SSB / SST, dentro = SSW / SST), 4)
#> R2_entre   dentro
#>     0.18     0.82

# Ese 18 % ENTRE es justo lo que se ahorra la asignacion proporcional
# (comparar con su deff de 0.82): estratificar renta lo que la particion
# en estratos explica de la variable de interes.

# La misma cuenta para las cuatro particiones del modulo 6, en %. Con estratos
# grandes, el ahorro de varianza (1 - deff) es casi exacto el R2_entre. Y
# R2_entre es el R^2 de la PARTICION, no el de la variable con la que se corto:
entre <- function(f) sum(tapply(agpop$acres92, f, length) *
                         (tapply(agpop$acres92, f, mean) - media_U)^2) / SST
R2_part <- c(region            = entre(agpop$region),
             cuartiles_acres87 = entre(corta4(agpop$acres87)),
             cuartiles_farms92 = entre(corta4(agpop$farms92)),
             al_azar           = entre(azar))
round(100 * rbind(R2_entre = R2_part, ahorro = 1 - opciones / V_mas), 2)
#>          region cuartiles_acres87 cuartiles_farms92 al_azar
#> R2_entre  18.00             46.09              1.37    0.00
#> ahorro    17.88             46.04              1.28   -0.09

# Puede la proporcional perder contra el MAS? Restando las dos varianzas
# sale una identidad exacta (la cita el modulo): pierde solo si
#   SSB  <  cota = suma_h (1 - N_h/N) S_h^2.
# Por region y por la particion al azar del modulo 6, en miles de millones:
cond_prop <- function(f) {
  Nh_ <- tapply(agpop$acres92, f, length)
  c(SSB  = sum(Nh_ * (tapply(agpop$acres92, f, mean) - media_U)^2),
    cota = sum((1 - Nh_ / N) * tapply(agpop$acres92, f, var)))
}
cond <- rbind(region = cond_prop(agpop$region), al_azar = cond_prop(azar))
round(cond / 1e9, 1)
#>             SSB  cota
#> region  99907.0 689.6
#> al_azar    14.4 541.6

# La region ni se acerca a la cota; el azar se queda muy por debajo, y por
# eso su deff del modulo 6 salio mayor que 1. La identidad da, ademas, la
# diferencia exacta de varianzas V_MAS - V_prop, y cuadra con el modulo 6:
dif <- (1 - 300 / N) * (cond[, "SSB"] - cond[, "cota"]) / (300 * (N - 1))
round(cbind(identidad = dif, modulo_6 = V_mas - opciones[c("region", "al_azar")]), 1)
#>          identidad   modulo_6
#> region  97006902.2 97006902.2
#> al_azar  -515394.3  -515394.3

cat("\n###BLOQUE-R10###\n")
# El efecto de diseno (deff) con las DOS muestras reales del material:
# agsrs (MAS, capitulo 2) y agstrat (estratificada proporcional) tienen el
# mismo n = 300 sobre la misma poblacion.
agsrs <- read.csv("CSV data sets for SDA 3e/agsrs.csv")
ee_srs <- sqrt((1 - 300 / N) * var(agsrs$acres92) / 300)
ee_str <- sqrt(V_str)
round(c(ee_mas = ee_srs, ee_estratificado = ee_str,
        deff_empirico = (ee_str / ee_srs)^2), 4)
#>           ee_mas ee_estratificado    deff_empirico
#>       18898.4344       16379.8727           0.7512

# deff = 0.75: las 300 entrevistas estratificadas rinden como
# 300 / 0.7512 = 399 entrevistas de un MAS: casi cien gratis. Ojo con
# redondear el deff a 0.75 antes de dividir, que da 400; la buena es la de abajo.
round(300 / (ee_str / ee_srs)^2, 0)
#> [1] 399

cat("\n###BLOQUE-R11###\n")
# Estratificado con probabilidades proporcionales (Gutierrez 5.3): dentro de
# cada estrato, las unidades entran con probabilidad proporcional a su tamano.
# BigLucy: 85 296 empresas en 3 niveles; x = empleados, y = ingresos.
suppressMessages(library(TeachingSampling))   # BigLucy, S.STPPS y E.STPPS
data(BigLucy)
table(BigLucy$Level)
#>    Big Medium  Small
#>   2905  25795  56596

mh <- c(Big = 60, Medium = 120, Small = 200)   # cuantas por estrato
set.seed(2026)
sel <- S.STPPS(BigLucy$Level, BigLucy$Employees, mh)   # sorteo PPT por estrato
sam <- sel[, 1]; psi <- sel[, 2]
est <- E.STPPS(data.frame(Income = BigLucy$Income[sam]), psi, mh,
               BigLucy$Level[sam])
round(est[, , "Income"], 2)
#>                       Big      Medium       Small  Population
#> Estimation     3518947.76 17175653.73 15192878.18 35887479.67
#> Standard Error   93910.11   542313.16   738161.38   920763.22
#> CVE                  2.67        3.16        4.86        2.57
#> DEFF                 1.46        2.58        2.41        0.33

# BigLucy es un censo: el total verdadero esta disponible para descubrir
# si el estimador acerto. (En una encuesta real, jamas.)
sum(BigLucy$Income)
#> [1] 36634733

cat("\n###BLOQUE-R12###\n")
# El motor por dentro, en el estrato Big: Hansen-Hurwitz. Cada empresa se
# sortea CON reemplazo con probabilidad psi_k proporcional a sus empleados,
# y el estimador promedia los cocientes y_k/psi_k.
big  <- BigLucy$Level[sam] == "Big"
d    <- BigLucy$Income[sam][big] / psi[big]
round(c(t_hat_Big = mean(d), ee_Big = sd(d) / sqrt(sum(big))), 0)
#> t_hat_Big    ee_Big
#>   3518948     93910

# Coincide con la columna Big del bloque anterior: E.STPPS hace esto
# mismo estrato a estrato y suma.

cat("\n###BLOQUE-R13###\n")
# Postestratificacion: agsrs se sorteo SIN mirar las regiones, asi que el
# numero de condados por region salio al azar. Pero los N_h del marco se
# conocen: se puede calibrar DESPUES de muestrear.
table(agsrs$region)
#>  NC  NE   S   W
#> 107  24 130  39

# El peso pasa de N/n (igual para todos) a N_h/n_h (el del estratificado):
w0 <- N / 300
n_obs  <- table(agsrs$region)
w_post <- as.numeric(Nh[agsrs$region]) / as.numeric(n_obs[agsrs$region])
# Nh_est es el tamano que la muestra ESTIMA para cada region con los pesos de
# partida (N/n por unidad). El peso nuevo es el viejo corregido por N_h/Nh_est:
# la postestratificacion es una razon dentro de cada postestrato.
data.frame(region = names(Nh), peso_antes = round(w0, 4),
           Nh = as.numeric(Nh), Nh_est = round(w0 * as.numeric(n_obs), 2),
           peso_despues = round(as.numeric(Nh) / as.numeric(n_obs), 4))
#>   region peso_antes   Nh  Nh_est peso_despues
#> 1     NC      10.26 1054 1097.82       9.8505
#> 2     NE      10.26  220  246.24       9.1667
#> 3      S      10.26 1382 1333.80      10.6308
#> 4      W      10.26  422  400.14      10.8205

# La suma de pesos ya no "casi" reconstruye N: lo reconstruye EXACTO.
round(c(antes = 300 * w0, despues = sum(w_post)), 2)
#>   antes despues
#>    3078    3078

# Contraste con la razon del capitulo 3, que tambien calibra: alli el factor
# g = t_x / t_x estimado es el MISMO para todos (un solo total que cuadrar) y
# los pesos calibrados NO suman N. Aqui hay un factor por postestrato y lo
# que se cuadra son los N_h, asi que su suma, N, cuadra tambien.
g_razon <- sum(agpop$acres87) / (w0 * sum(agsrs$acres87))
round(c(g_razon = g_razon, peso_razon = g_razon * w0,
        suma_pesos_razon = 300 * g_razon * w0, N = N), 4)
#>          g_razon       peso_razon suma_pesos_razon                N
#>           1.0366          10.6359        3190.7684        3078.0000

cat("\n###BLOQUE-R14###\n")
# La media postestratificada, a mano y con survey::postStratify.
ybar_post <- sum(w_post * agsrs$acres92) / sum(w_post)
round(ybar_post, 4)
#> [1] 299778.1

dis0 <- svydesign(id = ~1, weights = rep(w0, 300), fpc = rep(N, 300), data = agsrs)
disP <- postStratify(dis0, ~region, data.frame(region = names(Nh), Freq = as.numeric(Nh)))
svymean(~acres92, dis0)
#>           mean    SE
#> acres92 297897 18898
svymean(~acres92, disP)
#>           mean    SE
#> acres92 299778 17513

# El ee baja de 18 898 a 17 513 sin una sola entrevista mas: la calibracion
# recupera parte de la ganancia que el estratificado habria dado desde el
# diseno. Es el puente al capitulo 7.

# Y cuanto cuesta decidir tarde? NO es 17 513 contra los 16 380 del modulo 3:
# esas dos cifras salen de dos muestras distintas. La prima se mide sobre la
# poblacion, con la misma asignacion proporcional en las dos: el diseno fija
# los n_h; la postestratificacion los deja al azar, y eso anade un termino de
# segundo orden.
nh_prop    <- 300 * Wh
V_prop_pob <- sum(Wh^2 * (1 - nh_prop / as.numeric(Nh)) * S2h / nh_prop)
V_post_pob <- V_prop_pob + (1 - 300 / N) / 300^2 * sum((1 - Wh) * S2h)
round(c(ee_prop = sqrt(V_prop_pob), ee_post = sqrt(V_post_pob),
        prima_pct = 100 * (sqrt(V_post_pob / V_prop_pob) - 1)), 2)
#>   ee_prop   ee_post prima_pct
#>  21109.07  21272.24      0.77

# Con la muestra en la mano hay mas de una forma de estimar esa varianza. La
# que publica Lohr (la cita el texto del modulo) es la de la asignacion
# proporcional, usada como aproximacion: solo vale para un MAS y pide
# postestratos con bastantes casos en la muestra ("30 o asi"). La
# otra condiciona a los n_h que salieron: la formula del estratificado, con
# esos n_h en vez de unos fijados al disenar.
s2h_srs <- tapply(agsrs$acres92, agsrs$region, var)
ee_lohr <- sqrt((1 - 300 / N) * sum(Wh * s2h_srs) / 300)
ee_cond <- sqrt(sum(Wh^2 * (1 - as.numeric(n_obs) / as.numeric(Nh)) *
                    s2h_srs / as.numeric(n_obs)))
round(c(lohr_4.27 = ee_lohr, survey = SE(svymean(~acres92, disP))[[1]],
        condicional = ee_cond), 1)
#>   lohr_4.27      survey condicional
#>     17442.6     17513.4     17635.0

# Y survey no calcula ninguna de las dos: trata la postestratificacion como una
# CALIBRACION y estima la varianza de diseno del estimador calibrado,
# linealizando los residuos con los factores g_h = N_h / N_h estimado. Es la
# receta de Lohr con los factores de calibracion (la cita el texto), con un
# factor por postestrato, y reproduce su cifra:
g_h <- as.numeric(Nh) / (w0 * as.numeric(n_obs))
z_i <- g_h[match(agsrs$region, names(Nh))] *
       (agsrs$acres92 - tapply(agsrs$acres92, agsrs$region, mean)[agsrs$region])
print(round(c(survey = SE(svymean(~acres92, disP))[[1]],
              receta_calib = sqrt((1 - 300 / N) * var(z_i) / 300)), 4), digits = 9)
#>       survey receta_calib
#>   17513.4478   17513.4478

cat("\n###BLOQUE-R15###\n")
# La misma idea en machine learning, con rsample. Clase minoritaria: condados
# "grandes" (mas de un millon de acres agricolas). Al partir en 5 pliegues de
# validacion cruzada SIN estratificar, la proporcion de grandes baila de
# pliegue en pliegue; estratificando queda clavada.
suppressWarnings(suppressMessages(library(rsample)))
agpop$grande <- factor(ifelse(agpop$acres92 > 1e6, "grande", "normal"))
round(mean(agpop$grande == "grande"), 4)
#> [1] 0.05

prop_grande <- function(cv) sapply(cv$splits,
                                   function(s) mean(assessment(s)$grande == "grande"))

# TRAMPA REAL de rsample: strata= agrupa en silencio los estratos con menos
# del 10 % de los datos (pool = 0.1) y la estratificacion se apaga sola.
# Nuestra clase es el 5 %: hay que BAJAR pool o no estratifica nada.
set.seed(2026)
round(rbind(
  sin_estratificar = prop_grande(vfold_cv(agpop, v = 5)),
  pool_por_defecto = prop_grande(vfold_cv(agpop, v = 5, strata = grande)),
  pool_correcto    = prop_grande(vfold_cv(agpop, v = 5, strata = grande, pool = 0.02))
), 4)
#>                    [,1]   [,2]   [,3]   [,4]   [,5]
#> sin_estratificar 0.0536 0.0568 0.0422 0.0488 0.0488
#> pool_por_defecto 0.0584 0.0536 0.0422 0.0423 0.0537
#> pool_correcto    0.0503 0.0503 0.0503 0.0503 0.0489

cat("\n###BLOQUE-R15B###\n")
# RAZON EN EL ESTRATIFICADO. Dos maneras de juntar la razon del capitulo 3
# con los estratos de este:
#   COMBINADA: primero se suman los estratos, luego se hace UNA razon.
#   SEPARADA : primero la razon DENTRO de cada estrato, luego se suman.
# La combinada solo pide el total poblacional t_x; la separada pide los
# t_xh de cada estrato, que es mas informacion y no siempre se tiene.
tx  <- sum(agpop$acres87)
txh <- tapply(agpop$acres87, agpop$region, sum)

# Toda la diferencia entre las dos sale de aqui: las razones por region NO
# coinciden. Si coincidieran, los dos estimadores serian el mismo.
Bh_r <- tapply(agstrat$acres92, agstrat$region, mean) /
        tapply(agstrat$acres87, agstrat$region, mean)
round(c(Bh_r, combinada = sum(as.numeric(Nh) * tapply(agstrat$acres92, agstrat$region, mean)) /
                          sum(as.numeric(Nh) * tapply(agstrat$acres87, agstrat$region, mean))), 4)
#>        NC        NE         S         W combinada
#>    0.9751    0.8956    0.9935    1.0120    0.9900

# Las dos con survey, contra el estratificado sin auxiliar del modulo 3.
# Como agpop esta entera, se puede poner al lado la VERDAD:
rc <- predict(svyratio(~acres92, ~acres87, dis), total = tx)
rs <- predict(svyratio(~acres92, ~acres87, dis, separate = TRUE), total = txh)
sa <- svytotal(~acres92, dis)
comp <- rbind(sin_auxiliar = c(as.numeric(coef(sa)), as.numeric(SE(sa))),
              combinada    = c(as.numeric(rc$total), as.numeric(rc$se)),
              separada     = c(as.numeric(rs$total), as.numeric(rs$se)))
colnames(comp) <- c("total", "ee")
round(cbind(comp / 1e6, error_pct = 100 * (comp[, 1] / sum(agpop$acres92) - 1)), 3)
#>                total     ee error_pct
#> sin_auxiliar 909.736 50.417    -3.625
#> combinada    953.827  5.962     1.046
#> separada     954.334  5.724     1.100

# A mano, para ver que hay dentro de cada una. La COMBINADA linealiza con
# un solo B y corrige la varianza por (t_x / t_x estimado)^2:
Nn <- as.numeric(Nh); nn <- as.numeric(nh)
ty_str <- sum(Nn * tapply(agstrat$acres92, agstrat$region, mean))
tx_str <- sum(Nn * tapply(agstrat$acres87, agstrat$region, mean))
B_c    <- ty_str / tx_str
s2e_c  <- tapply(agstrat$acres92 - B_c * agstrat$acres87, agstrat$region, var)
V_c    <- (tx / tx_str)^2 * sum((1 - fh) * Nn^2 * s2e_c / nn)

# La SEPARADA hace lo mismo H veces, con su propia B_h y su propio t_xh:
s2e_s <- tapply(agstrat$acres92 - Bh_r[agstrat$region] * agstrat$acres87,
                agstrat$region, var)
V_s   <- sum((as.numeric(txh) / (Nn * tapply(agstrat$acres87, agstrat$region, mean)))^2 *
             (1 - fh) * Nn^2 * s2e_s / nn)
round(rbind(combinada = c(a_mano = B_c * tx, survey = as.numeric(rc$total),
                          ee_a_mano = sqrt(V_c), ee_survey = as.numeric(rc$se)),
            separada  = c(sum(as.numeric(txh) * Bh_r), as.numeric(rs$total),
                          sqrt(V_s), as.numeric(rs$se))), 0)
#>              a_mano    survey ee_a_mano ee_survey
#> combinada 953826982 953826982   5961684   5961684
#> separada  954334131 954334131   5724041   5724041

cat("\n###BLOQUE-R16###\n")
# EJERCICIO 1. Con agstrat, estimar el total nacional de acres agricolas con
# su intervalo del 95 %, y contrastarlo con el total verdadero de agpop.
est_total <- svytotal(~acres92, dis)
est_total
#>             total       SE
#> acres92 909736036 50417248
confint(est_total)
#>             2.5 %     97.5 %
#> acres92 810920045 1008552026

# La verdad (solo posible porque agpop es un censo):
sum(agpop$acres92)
#> [1] 943951718
# 943 951 718 cae dentro del intervalo: el diseno cumplio su promesa.

cat("\n###BLOQUE-R17###\n")
# EJERCICIO 2. El presupuesto crece a n = 400. Repartir con Neyman y decir
# cuanto se gana frente a la proporcional con el mismo n.
n_prop4 <- round(400 * as.numeric(Nh) / N)
n_ney4  <- round(400 * as.numeric(Nh) * Sh / sum(as.numeric(Nh) * Sh))
rbind(proporcional = n_prop4, Neyman = n_ney4)
#>               NC NE   S   W
#> proporcional 137 29 180  55
#> Neyman       115  7 136 142

round(c(ee_prop = sqrt(V_asig(n_prop4)), ee_neyman = sqrt(V_asig(n_ney4)),
        ganancia_pct = 100 * (1 - sqrt(V_asig(n_ney4)) / sqrt(V_asig(n_prop4)))), 2)
#>      ee_prop    ee_neyman ganancia_pct
#>     17924.66     14566.48        18.74

cat("\n###BLOQUE-R18###\n")
# EJERCICIO 3. En BigLucy, estimar el total de impuestos (Taxes) con un
# estratificado CLASICO (MAS dentro de cada nivel) de n = 380, repartido
# proporcionalmente: 13 / 115 / 252.
NhL <- table(BigLucy$Level)
nhL <- round(380 * as.numeric(NhL) / nrow(BigLucy))
set.seed(2026)
idx <- unlist(mapply(function(l, n_) sample(which(BigLucy$Level == l), n_),
                     names(NhL), nhL))
mL <- BigLucy[idx, ]
mL$Nh <- as.numeric(NhL[mL$Level])
mL$w  <- mL$Nh / rep(nhL, times = nhL)
disL <- svydesign(id = ~1, strata = ~Level, weights = ~w, fpc = ~Nh, data = mL)
svytotal(~Taxes, disL)
#>         total    SE
#> Taxes 1015706 48585
confint(svytotal(~Taxes, disL))
#>          2.5 %  97.5 %
#> Taxes 920480.9 1110931
sum(BigLucy$Taxes)
#> [1] 1008426

cat("\n###BLOQUE-R19###\n")
# EJERCICIO 4. Mismo n = 380 sobre BigLucy y la misma variable, Income, con
# dos estrategias dentro de los estratos: MAS (la muestra del ejercicio 3) o
# PPT por empleados (modulo 9). Se comparan los CV estimados.
cv_mas <- function(f) as.numeric(SE(svytotal(f, disL)) / coef(svytotal(f, disL)))
cv_ppt <- est["Standard Error", "Population", "Income"] /
          est["Estimation", "Population", "Income"]
round(100 * c(ppt_Income = cv_ppt, mas_Income = cv_mas(~Income),
              mas_Taxes = cv_mas(~Taxes)), 2)
#> ppt_Income mas_Income  mas_Taxes
#>       2.57       1.60       4.78

# Por que pierde el PPT: dentro de cada nivel, los ingresos siguen poco a los
# empleados, y los cocientes y/psi varian mucho.
round(sapply(split(BigLucy, BigLucy$Level),
             function(b) cor(b$Income, b$Employees)), 2)
#>    Big Medium  Small
#>   0.77   0.44   0.19

cat("\n###BLOQUE-R20###\n")
# EJERCICIO 5. Neyman necesita las S_h de la poblacion y nadie las tiene. En
# la practica se usan las s_h de una muestra anterior: aqui, agstrat. Se
# compara la asignacion que sale de ahi con la que saldria conociendo agpop.
s_h <- tapply(agstrat$acres92, agstrat$region, sd)
n_ney_s <- round(300 * as.numeric(Nh) * s_h / sum(as.numeric(Nh) * s_h))
round(rbind(s_muestral = s_h, S_poblacional = Sh,
            con_s = n_ney_s, con_S = n_neyman), 0)
#>                   NC    NE      S      W
#> s_muestral    172099 87450 231490 629433
#> S_poblacional 271303 79365 243956 835639
#> con_s             69     7    122    101
#> con_S             86     5    102    107

# Las desviaciones se equivocan mucho; el reparto, bastante. Y aun asi:
round(c(ee_con_s = sqrt(V_asig(n_ney_s)), ee_con_S = sqrt(V_asig(n_neyman)),
        perdida_pct = 100 * (sqrt(V_asig(n_ney_s) / V_asig(n_neyman)) - 1),
        ee_proporcional = sqrt(V_asig(n_prop))), 2)
#>        ee_con_s        ee_con_S     perdida_pct ee_proporcional
#>        17602.93        17290.78            1.81        21123.94

cat("\n###BLOQUE-R21###\n")
# EJERCICIO 6. Postestratificar un MAS CHICO: n = 40 sobre agpop. El
# Nordeste es el 7 % del marco, asi que su celda sale casi vacia.
set.seed(4401)
s40 <- agpop[sample(N, 40), ]
table(s40$region)
#> NC NE  S  W
#> 14  4 14  8

marco40 <- data.frame(region = names(Nh), Freq = as.numeric(Nh))
d40 <- svydesign(id = ~1, fpc = ~rep(N, 40), data = s40)
p40 <- postStratify(d40, ~region, marco40)
round(rbind(mas  = c(media = coef(svymean(~acres92, d40)), ee = SE(svymean(~acres92, d40))),
            post = c(coef(svymean(~acres92, p40)), SE(svymean(~acres92, p40)))), 2)
#>      media.acres92       ee
#> mas       346938.1 41209.38
#> post      323336.2 30052.12

# Fusionar la celda chica con su vecina, que es lo que se hace cuando no
# llega a los 30 de la muestra por celda del modulo 10:
s40$reg2 <- ifelse(s40$region %in% c("NE", "NC"), "NE+NC", s40$region)
marco2  <- data.frame(reg2 = c("NE+NC", "S", "W"),
                      Freq = c(sum(Nh[c("NE", "NC")]), Nh["S"], Nh["W"]))
p40b <- postStratify(svydesign(id = ~1, fpc = ~rep(N, 40), data = s40), ~reg2, marco2)
round(c(fusion = coef(svymean(~acres92, p40b)), ee = SE(svymean(~acres92, p40b)),
        verdad = mean(agpop$acres92)), 2)
#> fusion.acres92             ee         verdad
#>      318620.90       31164.74      306676.97

cat("\n###BLOQUE-R22###\n")
# EJERCICIO 7. Proporciones estratificadas con las ecs. 3.7 y 3.8 del modulo
# 3, sobre una encuesta de verdad: el cierre navideno de Arizona State, con
# cuatro estratos de empleados. Solo se analizan los que respondieron.
win <- read.csv("CSV data sets for SDA 3e/winter.csv")
win <- win[win$breakaga %in% c(1, 2), ]
win$si <- as.numeric(win$breakaga == 1)
Nh_w <- c(1374, 1960, 252, 95)              # del enunciado de Lohr
nh_w <- as.numeric(table(win$class))
Wh_w <- Nh_w / sum(Nh_w)
p_h  <- as.numeric(tapply(win$si, win$class, mean))
data.frame(estrato = 1:4, Nh = Nh_w, nh = nh_w, p_h = round(p_h, 4))
#>   estrato   Nh  nh    p_h
#> 1       1 1374 232 0.2802
#> 2       2 1960 514 0.1070
#> 3       3  252  86 0.1279
#> 4       4   95  67 0.1343

# A mano con la 3.7 y la 3.8, y con survey:
p_str <- sum(Wh_w * p_h)
V_w   <- sum((1 - nh_w / Nh_w) * Wh_w^2 * p_h * (1 - p_h) / (nh_w - 1))
win$pesow <- (Nh_w / nh_w)[win$class]
win$Nhw   <- Nh_w[win$class]
dis_w <- svydesign(id = ~1, strata = ~class, weights = ~pesow, fpc = ~Nhw, data = win)
round(c(p_formula = p_str, ee_formula = sqrt(V_w),
        p_survey = coef(svymean(~si, dis_w)), ee_survey = SE(svymean(~si, dis_w))[[1]],
        total_personas = sum(Nh_w * p_h), poblacion = sum(Nh_w)), 6)
#>      p_formula     ee_formula    p_survey.si      ee_survey total_personas
#>       0.173778       0.012019       0.173778       0.012019     639.678275
#>      poblacion
#>    3681.000000

cat("\n###BLOQUE-R23###\n")
# EJERCICIO 8. Razon COMBINADA sobre una muestra estratificada de verdad:
# 60 novelas policiacas nominadas al Edgar, en 12 estratos de 4 a 6 libros.
# Cuantos detectives hombres hay por cada detective mujer?
mys <- read.csv("CSV data sets for SDA 3e/mysteries.csv")
table(mys$stratum)
#>  1  2  3  4  5  6  7  8  9 10 11 12
#>  6  6  6  4  4  4  6  6  6  4  4  4

dis_m <- svydesign(id = ~1, strata = ~stratum, weights = ~p1weight,
                   fpc = ~popsize, data = mys)
razon <- svyratio(~mdetect, ~fdetect, dis_m)
round(c(razon = coef(razon)[[1]], ee = SE(razon)[[1]],
        confint(razon)[1, ],
        total_hombres = coef(svytotal(~mdetect, dis_m))[[1]],
        total_mujeres = coef(svytotal(~fdetect, dis_m))[[1]]), 3)
#>         razon            ee         2.5 %        97.5 % total_hombres
#>         3.909         1.126         1.701         6.116       688.917
#> total_mujeres
#>       176.250
