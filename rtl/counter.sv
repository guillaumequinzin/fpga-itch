module counter (
    input  logic       clk,
    input  logic       rst,
    output logic [3:0] count
);
    always_ff @(posedge clk) begin
        // TODO: if rst, set count to 0; else count goes up by 1
    end
endmodule