include <BOSL2/std.scad>
include <MyUtils.scad>

cast_t = 3;
case_w = 60;
case_h = 40;
display_w = 50;
display_h = 30;
case_rounding = 2;


border_t = 5;
b_cut_w = 3;
b_cut_t = 2;

frame_t = 4;
frame_side_w = ( case_w - display_w ) / 2;
frame_side_h = case_h;
frame_side_cut_t = 2;
frame_side_cut_w = 2;
frame_side_cut_h = frame_side_w - 8 ;

frame_w = frame_side_w + frame_side_cut_w * 2;

case_size = [case_w, case_h, cast_t];
display_area = [display_w, display_h, cast_t + 1];


module frame() {
    diff ("cut",keep="border")
        cuboid(case_size,  anchor=BOTTOM)
        tag("cut")attach(TOP,TOP,inside=true,shiftout=0.01) cuboid(display_area)
        tag("border")attach(BOT, TOP,align=LEFT) color("green")border(frame_side_w,frame_side_h, border_t, b_cut_w, b_cut_t);
    
}

$frame();


cuboid(case_size, rounding=case_rounding, edges=TOP, anchor=BOTTOM)
attach(BOT, TOP, align=LEFT) color("green")border(frame_side_w,frame_side_h, border_t, b_cut_w, b_cut_t);