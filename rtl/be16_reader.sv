// Reads a 2-byte big-endian number from a stream that brings one byte per clock.
//
// This is what unpack() in mold.py does for each message length:
//     n = int.from_bytes(packet[pos:pos + 2], "big")
// In hardware the 2 bytes don't arrive together, so we must remember the first one.
//
//   clock tick    1      2      3
//   valid         1      1      0
//   data         0x01   0x2C    -
//   done          0      0      1       <- one tick after the second byte went in
//   value         -      -    0x012C    <- 300
module be16_reader (
    input  logic        clk, rst,
    input  logic [7:0]  data,    // the byte arriving now...
    input  logic        valid,   // ...but only when this is 1
    output logic [15:0] value,   // the finished number
    output logic        done     // 1 for exactly one tick, when value is ready
);
    logic [7:0] high;            // remembers the first byte
    logic       have_high;       // 0 = waiting for the first byte, 1 = waiting for the second

    always_ff @(posedge clk) begin
        if (rst) begin
            // TODO 1: start clean. Set have_high and done to 0.
        end else begin
            // TODO 2: done is normally 0. Write that first:  done <= 1'b0;
            //         A later line in this block can still override it with 1.

            // TODO 3: only do something when valid is 1:  if (valid) begin ... end
            //
            //   If we don't have the high byte yet:
            //       save data in high, and set have_high to 1
            //   Otherwise (this is the second byte):
            //       value gets both bytes side by side:  {high, data}
            //       done gets 1
            //       have_high goes back to 0, ready for the next number
        end
    end
endmodule
