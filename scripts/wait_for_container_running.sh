for i in {1..10}; do
    if [ "`docker inspect -f {{.State.Running}} easy-round-up`" != "true" ]; then
        sleep 10;
    else
        break
    fi
done
