include <BOSL2/std.scad>
include <type_c_female.scad>

//include <usb-c-female-case-holder.scad>

base_w = 90;
base_h = 78;
base_t = 1;

display_w = 84;
display_h = 64;
display_t = 10;

case_w = base_w + 10;
case_h = base_h + 10;
case_t = 8;
case_rounding = 2;

inside_w = display_w;
inside_h = display_h+10;
inside_t = 20;

display_low_y_offset = 10;

usb_shift = 4;

pcb = [base_w, base_h, base_t];
d_area = [ display_w, display_h, display_t];
in_area = [ inside_w, inside_h, inside_t];
case_size = [case_w, case_h, case_t];

module cut_part(){ 
    
    cuboid(pcb) {
        attach(TOP, TOP, inside=true)
            back(display_low_y_offset)
               cuboid(pcb);
        attach(TOP, BOT,align = FRONT ,shiftin=0.01)
            back(display_low_y_offset)
               cuboid(d_area);
        attach(BOT, TOP,align = FRONT ,shiftin=0.01)
            back(display_low_y_offset)
                cuboid(in_area);
    }
}

diff("hole") {
    tag("body")cuboid(case_size, rounding=case_rounding, edges=TOP)
    tag("hole")
    back(usb_shift)
    attach(RIGHT,RIGHT, inside=true, align = FRONT+DOWN,shiftout=0.1)
        color("green")usb_f();
    tag("hole")cut_part();

}


*cuboid(case_size, rounding=case_rounding, edges=TOP)
    back(10)
    attach(RIGHT,RIGHT, inside=true, align = FRONT+DOWN, shiftout=0.1)
        color("green")usb_f();


