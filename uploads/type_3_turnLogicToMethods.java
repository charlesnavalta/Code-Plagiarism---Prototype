package testing1.Orig;


import java.util.ArrayList;
import java.util.List;

public class type_3_turnLogicToMethods {

    // Helper class to hold our two lists since Java can't return tuples
    static class PartitionResult {
        List<Integer> left;
        List<Integer> right;

        PartitionResult(List<Integer> left, List<Integer> right) {
            this.left = left;
            this.right = right;
        }
    }

    /** Helper method to handle the looping and array division. */
    public static PartitionResult partition(List<Integer> arr, int pivot) {
        List<Integer> left = new ArrayList<>();
        List<Integer> right = new ArrayList<>();

        // Iterate through everything except the pivot (the last element)
        for (int i = 0; i < arr.size() - 1; i++) {
            if (arr.get(i) <= pivot) {
                left.add(arr.get(i));
            } else {
                right.add(arr.get(i));
            }
        }

        return new PartitionResult(left, right);
    }

    public static List<Integer> quickSort(List<Integer> arr) {
        // Base case
        if (arr.size() <= 1) {
            return arr;
        }

        int pivot = arr.get(arr.size() - 1);
        
        // The loop is gone! Replaced by a function call to our new method.
        PartitionResult parts = partition(arr, pivot);

        // Recursively sort left and right, then combine them
        List<Integer> result = new ArrayList<>();
        result.addAll(quickSort(parts.left));
        result.add(pivot);
        result.addAll(quickSort(parts.right));

        return result;
    }

    public static void main(String[] args) {
        List<Integer> data = new ArrayList<>(List.of(10, 7, 8, 9, 1, 5));
        System.out.println(quickSort(data));
    }
}
