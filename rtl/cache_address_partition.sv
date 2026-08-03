module cache_address_partition #(
    parameter int ADDR_W = 40
) (
    input  logic [ADDR_W-1:0] byte_addr,
    output logic [ADDR_W-27:0] tag,
    output logic [9:0] bank,
    output logic [2:0] group,
    output logic [1:0] mat,
    output logic [5:0] row,
    output logic [1:0] beat,
    output logic [2:0] byte_offset
);
    initial begin
        if (ADDR_W < 27) $fatal(1, "ADDR_W must be at least 27");
    end

    always_comb begin
        byte_offset = byte_addr[2:0];
        beat        = byte_addr[4:3];
        row         = byte_addr[10:5];
        mat         = byte_addr[12:11];
        group       = byte_addr[15:13];
        bank        = byte_addr[25:16];
        tag         = byte_addr[ADDR_W-1:26];
    end
endmodule

