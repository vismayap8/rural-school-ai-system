import java.util.ArrayList;
import java.util.Scanner;
public class Main{
    public static void main(String[]args){
        ArrayList<String>names=new ArrayList;
        names.add("a");
        names.add("b");
        names.add("c");
        names.add("d");
        Scanner sc = new Scanner(System.in);
        String name=sc.nextLine();
        if(names.contains(name)){
            System.out.println("Element Found");
        }
        else{
            System.out.println("Element not found")
        }
         sc.close();

    }
}