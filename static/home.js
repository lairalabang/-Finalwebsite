
import javax.swing.*;
import javax.swing.table.*;
import java.awt.*;
import java.awt.event.*;
import java.io.*;
import java.text.*;
import java.util.*;

public class AdminDashboard extends JFrame {
    private DefaultTableModel model;
    private JTable table;
    private JTextField tfSearch;
    private JComboBox<String> cbFilter;
    private JLabel lblTotal, lblPending, lblRevenue, lblShowing;

    public AdminDashboard() {
        super("Admin Dashboard — Orders");
        setDefaultCloseOperation(JFrame.EXIT_ON_CLOSE);
        setSize(1000, 600);
        setLocationRelativeTo(null);
        initUI();
    }

    private void initUI() {
        // Top-level layout
        JPanel root = new JPanel(new BorderLayout(12, 12));
        root.setBorder(BorderFactory.createEmptyBorder(12, 12, 12, 12));
        add(root);

        // --- Sidebar (left) ---
        JPanel sidebar = new JPanel();
        sidebar.setPreferredSize(new Dimension(220, 0));
        sidebar.setLayout(new BoxLayout(sidebar, BoxLayout.Y_AXIS));
        sidebar.setBackground(new Color(12, 18, 32));
        sidebar.setBorder(BorderFactory.createEmptyBorder(12, 12, 12, 12));

        JLabel brand = new JLabel("Admin Panel");
        brand.setForeground(Color.WHITE);
        brand.setFont(brand.getFont().deriveFont(Font.BOLD, 18f));
        sidebar.add(brand);
        sidebar.add(Box.createVerticalStrut(8));

        String[] nav = {"Orders", "Products", "Customers", "Reports", "Settings"};
        for (String n : nav) {
            JButton btn = new JButton(n);
            btn.setAlignmentX(Component.LEFT_ALIGNMENT);
            btn.setMaximumSize(new Dimension(Integer.MAX_VALUE, 36));
            sidebar.add(btn);
            sidebar.add(Box.createVerticalStrut(6));
        }

        JButton exportBtn = new JButton("Export CSV");
        exportBtn.setAlignmentX(Component.LEFT_ALIGNMENT);
        exportBtn.addActionListener(e -> exportCSV());
        sidebar.add(Box.createVerticalGlue());
        sidebar.add(exportBtn);

        root.add(sidebar, BorderLayout.WEST);

        // --- Main area ---
        JPanel main = new JPanel(new BorderLayout(8, 8));

        // Top bar with search + filters + stats
        JPanel topbar = new JPanel(new BorderLayout(10, 10));

        JPanel leftControls = new JPanel(new FlowLayout(FlowLayout.LEFT, 8, 6));
        tfSearch = new JTextField(28);
        tfSearch.addKeyListener(new KeyAdapter() {
            @Override public void keyReleased(KeyEvent e) { refreshTable(); }
        });
        leftControls.add(new JLabel("Search:"));
        leftControls.add(tfSearch);

        cbFilter = new JComboBox<>(new String[]{"All", "pending", "paid", "shipped"});
        cbFilter.addActionListener(e -> refreshTable());
        leftControls.add(new JLabel("Status:"));
        leftControls.add(cbFilter);

        JButton refresh = new JButton("Refresh");
        refresh.addActionListener(e -> refreshTable());
        leftControls.add(refresh);

        topbar.add(leftControls, BorderLayout.WEST);

        JPanel stats = new JPanel(new FlowLayout(FlowLayout.RIGHT, 12, 6));
        lblTotal = new JLabel("Total: 0");
        lblPending = new JLabel("Pending: 0");
        lblRevenue = new JLabel("Revenue: ₱0.00");
        stats.add(lblTotal); stats.add(lblPending); stats.add(lblRevenue);
        topbar.add(stats, BorderLayout.EAST);

        main.add(topbar, BorderLayout.NORTH);

        // Table
        String[] cols = {"Order ID", "Customer", "Items", "Total", "Status", "Date"};
        model = new DefaultTableModel(cols, 0) {
            @Override public boolean isCellEditable(int row, int col) { return false; }
        };
        table = new JTable(model);
        table.setSelectionMode(ListSelectionModel.SINGLE_SELECTION);
        table.setAutoCreateRowSorter(true);

        JScrollPane scroll = new JScrollPane(table);
        main.add(scroll, BorderLayout.CENTER);

        // Bottom actions
        JPanel bottom = new JPanel(new FlowLayout(FlowLayout.LEFT, 8, 6));
        JButton viewBtn = new JButton("View");
        JButton toggleBtn = new JButton("Mark Paid / Toggle Pending");
        bottom.add(viewBtn); bottom.add(toggleBtn);
        lblShowing = new JLabel("Showing 0 orders");
        bottom.add(lblShowing);

        viewBtn.addActionListener(e -> viewOrder());
        toggleBtn.addActionListener(e -> toggleStatus());

        main.add(bottom, BorderLayout.SOUTH);

        root.add(main, BorderLayout.CENTER);

        // Sample data load
        loadSampleData();
        refreshTable();
    }

    // --- Sample data store ---
    private java.util.List<Order> orders = new ArrayList<>();

    private void loadSampleData() {
        // In a real app replace with DB/API
        orders.clear();
        orders.add(new Order("ORD-1001","Maria Santos",3,2499.50,"pending","2025-10-30"));
        orders.add(new Order("ORD-1002","Juan Dela Cruz",1,699.00,"paid","2025-10-29"));
        orders.add(new Order("ORD-1003","Ana Reyes",2,1298.00,"shipped","2025-10-28"));
        orders.add(new Order("ORD-1004","Kevin Ortiz",5,4999.00,"pending","2025-10-31"));

        // you can persist to a file if needed
    }

    private void refreshTable() {
        String q = tfSearch.getText().trim().toLowerCase();
        String f = (String) cbFilter.getSelectedItem();

        model.setRowCount(0);
        double totalRevenue = 0;
        int pendingCount = 0;

        for (Order o : orders) {
            if (!f.equals("All") && !o.status.equalsIgnoreCase(f)) continue;
            if (!q.isEmpty()) {
                if (!(o.id.toLowerCase().contains(q) || o.customer.toLowerCase().contains(q))) continue;
            }
            model.addRow(new Object[]{o.id, o.customer, o.items, String.format("₱%.2f", o.total), o.status, o.date});
            totalRevenue += o.total;
            if (o.status.equalsIgnoreCase("pending")) pendingCount++;
        }
        lblTotal.setText("Total: " + orders.size());
        lblPending.setText("Pending: " + pendingCount);
        lblRevenue.setText("Revenue: ₱" + String.format("%.2f", totalRevenue));
        lblShowing.setText("Showing " + model.getRowCount() + " orders");
    }

    private void viewOrder() {
        int r = table.getSelectedRow();
        if (r == -1) { JOptionPane.showMessageDialog(this, "Select an order first.", "No selection", JOptionPane.INFORMATION_MESSAGE); return; }
        int modelRow = table.convertRowIndexToModel(r);
        String id = (String) model.getValueAt(modelRow, 0);
        Order o = findById(id);
        if (o == null) return;
        String msg = String.format("Order %s
Customer: %s
Items: %d
Total: ₱%.2f
Status: %s
Date: %s",
                o.id, o.customer, o.items, o.total, o.status, o.date);
        JOptionPane.showMessageDialog(this, msg, "Order Details", JOptionPane.INFORMATION_MESSAGE);
    }

    private void toggleStatus() {
        int r = table.getSelectedRow();
        if (r == -1) { JOptionPane.showMessageDialog(this, "Select an order first.", "No selection", JOptionPane.INFORMATION_MESSAGE); return; }
        int modelRow = table.convertRowIndexToModel(r);
        String id = (String) model.getValueAt(modelRow, 0);
        Order o = findById(id);
        if (o == null) return;
        if (o.status.equalsIgnoreCase("pending")) o.status = "paid";
        else if (o.status.equalsIgnoreCase("paid")) o.status = "pending";
        else o.status = "pending"; // for shipped or others toggle to pending
        refreshTable();
    }

    private Order findById(String id) {
        for (Order o : orders) if (o.id.equals(id)) return o; return null;
    }

    private void exportCSV() {
        JFileChooser fc = new JFileChooser();
        fc.setSelectedFile(new File("orders.csv"));
        int ok = fc.showSaveDialog(this);
        if (ok != JFileChooser.APPROVE_OPTION) return;
        File f = fc.getSelectedFile();
        try (PrintWriter pw = new PrintWriter(f, "UTF-8")) {
            pw.println("Order ID,Customer,Items,Total,Status,Date");
            for (Order o : orders) {
                pw.printf("%s,%s,%d,%.2f,%s,%s
", o.id, o.customer.replaceAll(","," "), o.items, o.total, o.status, o.date);
            }
            JOptionPane.showMessageDialog(this, "Exported to " + f.getAbsolutePath());
        } catch (Exception ex) {
            JOptionPane.showMessageDialog(this, "Error exporting: " + ex.getMessage(), "Error", JOptionPane.ERROR_MESSAGE);
        }
    }

    // --- Order record ---
    static class Order {
        String id, customer, status, date;
        int items; double total;
        Order(String id,String customer,int items,double total,String status,String date){
            this.id=id; this.customer=customer; this.items=items; this.total=total; this.status=status; this.date=date;
        }
    }

    public static void main(String[] args) {
        SwingUtilities.invokeLater(() -> {
            AdminDashboard app = new AdminDashboard();
            app.setVisible(true);
        });
    }
}
