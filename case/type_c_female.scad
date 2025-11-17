include <BOSL2/std.scad>

usb_p1_w = 7;
usb_p2_w = 4;
usb_p3_w = 4;

usb_h = 8.5;
usb_t = 2.5;
usb_tt = 1;

p1 = [usb_p1_w, usb_h, usb_t];
p2 = [usb_p2_w, usb_h, usb_t];
p3 = [usb_p3_w, usb_h, usb_tt];

module usb_f() {
   cuboid(p1, rounding=0.4, edges=[[1,1,1,1],[0,0,0,0],[0,0,0,0]])
        attach(LEFT,RIGHT)cuboid(p2)
        attach(LEFT,RIGHT)cuboid(p3);
}