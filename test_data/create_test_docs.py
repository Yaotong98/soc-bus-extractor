"""Create realistic SOC bus verification test documents."""

from openpyxl import Workbook
from docx import Document
from pathlib import Path


def create_bus_map_excel(path: Path):
    """Create a realistic bus access map spreadsheet."""
    wb = Workbook()

    # Sheet 1: CPU subsystem bus map
    ws1 = wb.active
    ws1.title = "CPU_Subsys"
    ws1.append(["Master IP", "Slave IP", "Target Start", "Target End", "Protocol", "Access Type", "Constraints"])
    ws1.append(["CPU_A", "SRAM_0", "0x0000_0000", "0x0000_FFFF", "AXI", "read-write", ""])
    ws1.append(["CPU_A", "UART_0", "0x0001_0000", "0x0001_0FFF", "APB", "read-write", "低功耗模式下仅支持 read"])
    ws1.append(["CPU_A", "SPI_0", "0x0001_1000", "0x0001_1FFF", "APB", "read-write", ""])
    ws1.append(["CPU_A", "GPIO_0", "0x0001_2000", "0x0001_2FFF", "APB", "read-write", ""])
    ws1.append(["CPU_A", "Timer_0", "0x0001_3000", "0x0001_3FFF", "APB", "read-write", "安全等级 2 以上可访问"])
    ws1.append(["CPU_B", "SRAM_0", "0x0000_0000", "0x0000_FFFF", "AXI", "read-write", ""])
    ws1.append(["CPU_B", "DDR_0", "0x4000_0000", "0x7FFF_FFFF", "AXI", "read-write", "需要 MMU 配置"])

    # Sheet 2: GPU subsystem bus map
    ws2 = wb.create_sheet("GPU_Subsys")
    ws2.append(["Master IP", "Slave IP", "Target Start", "Target End", "Protocol", "Access Type", "Constraints"])
    ws2.append(["GPU_A", "VRAM_0", "0x8000_0000", "0xBFFF_FFFF", "AXI", "read-write", ""])
    ws2.append(["GPU_A", "Display_0", "0xC000_0000", "0xC000_FFFF", "AHB", "write-only", "仅显示控制器可写"])
    ws2.append(["GPU_A", "DMA_0", "0xC001_0000", "0xC001_FFFF", "AXI", "read-write", ""])

    # Sheet 3: DMA subsystem
    ws3 = wb.create_sheet("DMA_Subsys")
    ws3.append(["Master IP", "Slave IP", "Target Start", "Target End", "Protocol", "Access Type", "Constraints"])
    ws3.append(["DMA_0", "SRAM_0", "0x0000_0000", "0x0000_FFFF", "AXI", "read-write", ""])
    ws3.append(["DMA_0", "UART_0", "0x0001_0000", "0x0001_0FFF", "APB", "write-only", "DMA 仅可写 UART"])
    ws3.append(["DMA_0", "SPI_0", "0x0001_1000", "0x0001_1FFF", "APB", "write-only", ""])

    wb.save(path)
    wb.close()


def create_bus_map_docx(path: Path):
    """Create a realistic bus verification Word document."""
    doc = Document()

    doc.add_heading("SOC 总线访问矩阵 - 子系统互联", level=1)
    doc.add_paragraph(
        "本文档描述了 SOC 芯片各子系统之间的总线访问关系。"
        "所有访问路径均经过安全等级验证。"
    )

    doc.add_heading("1. 中央互联 (Central Interconnect)", level=2)
    doc.add_paragraph(
        "中央互联连接 CPU 子系统、GPU 子系统和 DMA 控制器。"
        "支持 AXI4 协议，64-bit 数据总线。"
    )

    table1 = doc.add_table(rows=5, cols=4)
    table1.rows[0].cells[0].text = "Master"
    table1.rows[0].cells[1].text = "Slave"
    table1.rows[0].cells[2].text = "Address Range"
    table1.rows[0].cells[3].text = "Protocol"
    table1.rows[1].cells[0].text = "CPU_A"
    table1.rows[1].cells[1].text = "SRAM_0"
    table1.rows[1].cells[2].text = "0x0000_0000 - 0x0000_FFFF"
    table1.rows[1].cells[3].text = "AXI"
    table1.rows[2].cells[0].text = "CPU_B"
    table1.rows[2].cells[1].text = "SRAM_0"
    table1.rows[2].cells[2].text = "0x0000_0000 - 0x0000_FFFF"
    table1.rows[2].cells[3].text = "AXI"
    table1.rows[3].cells[0].text = "GPU_A"
    table1.rows[3].cells[1].text = "SRAM_0"
    table1.rows[3].cells[2].text = "0x0000_0000 - 0x0000_FFFF"
    table1.rows[3].cells[3].text = "AXI"
    table1.rows[4].cells[0].text = "DMA_0"
    table1.rows[4].cells[1].text = "SRAM_0"
    table1.rows[4].cells[2].text = "0x0000_0000 - 0x0000_FFFF"
    table1.rows[4].cells[3].text = "AXI"

    doc.add_heading("2. 外设总线 (Peripheral Bus)", level=2)
    doc.add_paragraph(
        "外设总线使用 APB 协议，连接低速外设。"
        "CPU 和 DMA 均可访问外设总线。"
    )

    table2 = doc.add_table(rows=5, cols=4)
    table2.rows[0].cells[0].text = "Master"
    table2.rows[0].cells[1].text = "Slave"
    table2.rows[0].cells[2].text = "Address Range"
    table2.rows[0].cells[3].text = "Protocol"
    table2.rows[1].cells[0].text = "CPU_A"
    table2.rows[1].cells[1].text = "UART_0"
    table2.rows[1].cells[2].text = "0x0001_0000 - 0x0001_0FFF"
    table2.rows[1].cells[3].text = "APB"
    table2.rows[2].cells[0].text = "CPU_A"
    table2.rows[2].cells[1].text = "SPI_0"
    table2.rows[2].cells[2].text = "0x0001_1000 - 0x0001_1FFF"
    table2.rows[2].cells[3].text = "APB"
    table2.rows[3].cells[0].text = "DMA_0"
    table2.rows[3].cells[1].text = "UART_0"
    table2.rows[3].cells[2].text = "0x0001_0000 - 0x0001_0FFF"
    table2.rows[3].cells[3].text = "APB"
    table2.rows[4].cells[0].text = "DMA_0"
    table2.rows[4].cells[1].text = "SPI_0"
    table2.rows[4].cells[2].text = "0x0001_1000 - 0x0001_1FFF"
    table2.rows[4].cells[3].text = "APB"

    doc.add_heading("3. 约束条件", level=2)
    doc.add_paragraph("以下约束适用于所有总线访问：")
    doc.add_paragraph("• 低功耗模式下，UART 仅支持 read 操作", style="List Bullet")
    doc.add_paragraph("• 安全等级 2 以上才可访问 Timer_0", style="List Bullet")
    doc.add_paragraph("• DMA 控制器仅可写 UART 和 SPI", style="List Bullet")
    doc.add_paragraph("• GPU Display 模块仅支持 write 操作", style="List Bullet")

    doc.save(path)


def create_protocol_spec(path: Path):
    """Create a simplified AXI protocol specification."""
    spec = """
# AXI4 Protocol Specification (Simplified)

## Overview
AXI4 (Advanced eXtensible Interface) is a burst-capable bus protocol
supporting separate read and write data channels.

## Key Features
- Separate read/write address channels
- Burst transfers up to 256 beats
- 64-bit data bus width
- Out-of-order transaction completion
- Outstanding transaction support (up to 16)

## Transaction Types
- read: Master reads data from slave
- write: Master writes data to slave
- read-write: Bidirectional access (mapped to separate read/write channels)

## Address Space
- 32-bit or 64-bit addressing
- Byte-addressable
- Support for narrow transfers within burst

## Signal Interface
- AW channel: Write address
- W channel: Write data
- B channel: Write response
- AR channel: Read address
- R channel: Read data

## Constraints
- All accesses must respect power domain boundaries
- Security level checks performed at interconnect
- Low-power mode restrictions apply per peripheral
"""
    path.write_text(spec.strip(), encoding="utf-8")


if __name__ == "__main__":
    output_dir = Path(__file__).parent
    create_bus_map_excel(output_dir / "soc_bus_map.xlsx")
    create_bus_map_docx(output_dir / "soc_bus_desc.docx")
    create_protocol_spec(output_dir / "axi_spec.txt")
    print("Test documents created in", output_dir)
