include <BOSL2/std.scad>

border_rounding = 3;


module border(x,y,z, cut_x, cut_z) {
    border_size = [x, y, z];
    cut_size = [cut_x,y,cut_z];
    diff()
    cuboid(border_size, rounding=border_rounding,edges = [[0,0,0,0],[1,0,0,0],[0,0,0,0]])
        attach(RIGHT+TOP,RIGHT+TOP,inside=true,shiftout=0.01) color("green")cuboid(cut_size);
}



