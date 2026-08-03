// Functional model of the physical PMOS precharge device.  precharge_n=0
// charges the single-ended read bitline to VDD; in evaluate it releases RBL.
module cache_read_bitline_precharge (
    input  logic precharge_n,
    inout  tri   rbl
);
    bufif0 (pull1, highz0) u_precharge (rbl, 1'b1, precharge_n);
endmodule

