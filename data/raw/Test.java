public class Test {
    // Method 1
    public int add(int a, int b) {
        int sum = a + b;
        return sum;
    }

    // Method 2: Type-1 clone of Method 1 (exact tokens match, different whitespace)
    public int addCopy(int a, int b) {  
        int sum = a + b;
        return sum;
    }

    // Method 3: Type-2 clone of Method 1 (renamed identifiers)
    public int addition(int x, int y) {
        int total = x + y;
        return total;
    }

    // Method 4: Completely different method
    public void printHello() {
        System.out.println("Hello World");
    }
}
