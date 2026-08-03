load gf180_pcell_smoke -new
box 0 0 1 1
magic::gencell gf180mcu::nfet_03v3 MN0 w 0.70 l 0.50 guard 0 glc 1 grc 1 gtc 0 gbc 0
select cell MN0
flatten
select clear
save
extract all
ext2spice lvs
ext2spice -o /home/srimanth/cache_tile/layout/gf180_pcell_smoke.spice
quit
